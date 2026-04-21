from __future__ import annotations

import logging
import re
from typing import Optional

import jieba

from app.core.utils import load_stopwords, load_domain_words, detect_language, split_sentences
from app.core.tokenizer import Tokenizer
from app.core.depparser import get_structural_words
from app.core.features import YAKEFeatureCalculator
from app.core.scoring import ScoreCalculator, DynamicSelector, DEFAULT_WEIGHTS
from app.core.english_extractor import extract_english_keywords, split_english_sentences

logger = logging.getLogger(__name__)

jieba.initialize()

_VERY_SHORT_POS = {"n", "nr", "ns", "nt", "nz", "vn", "v", "a", "an", "i", "j", "l"}
_SHORT_EXTRA_ROLES = {"nmod", "amod"}

_DEFAULT_CONFIG = {
    "base_ratio": 0.03,
    "min_per_sentence": 2,
    "weights": DEFAULT_WEIGHTS,
    "fallback_min_structural": 5,
}

# Contiguous English word sequences (stops at Chinese chars / newlines)
_EN_SEQ_RE = re.compile(r'[A-Za-z][A-Za-z\'\-]*(?:[ \t]+[A-Za-z][A-Za-z\'\-]*)*')


def _has_significant_english(text: str) -> bool:
    """True when text has 3+ English words of length ≥ 3 (triggers mixed pipeline)."""
    words = [m.group() for m in re.finditer(r'[A-Za-z]{3,}', text)]
    return len(words) >= 3


def _split_mixed_text(text: str) -> tuple[str, str]:
    """
    Returns (zh_text, en_text).
    zh_text : English sequences replaced by spaces — safe for jieba.
    en_text : English sequences joined with '. ' — sentence boundaries for spaCy.
    """
    en_parts = [m.group().strip() for m in _EN_SEQ_RE.finditer(text) if len(m.group().strip()) >= 3]
    zh_text = _EN_SEQ_RE.sub(' ', text)
    en_text = '. '.join(en_parts)
    return zh_text, en_text


def _classify_paragraph(text: str, sentences: list[str]) -> str:
    n_sent = len(sentences)
    n_char = len(text)
    if n_sent <= 1 or n_char < 60:
        return "very_short"
    if n_sent <= 3 or n_char < 200:
        return "short"
    return "long"


class KeywordExtractor:
    def __init__(self, config: Optional[dict] = None):
        cfg = {**_DEFAULT_CONFIG, **(config or {})}
        stopwords = load_stopwords()
        self.tokenizer = Tokenizer(stopwords=stopwords)
        self.feature_calculator = YAKEFeatureCalculator()
        self.scorer = ScoreCalculator(weights=cfg["weights"])
        self.domain_words = load_domain_words()
        self.fallback_min = cfg["fallback_min_structural"]
        self._base_ratio = cfg["base_ratio"]
        self._min_per_sentence = cfg["min_per_sentence"]

    def _make_selector(self, para_type: str) -> DynamicSelector:
        if para_type == "very_short":
            return DynamicSelector(base_ratio=0.08, min_per_sentence=4)
        if para_type == "short":
            return DynamicSelector(base_ratio=0.05, min_per_sentence=3)
        return DynamicSelector(base_ratio=self._base_ratio, min_per_sentence=self._min_per_sentence)

    def extract(self, text: str, local_dict: Optional[dict] = None) -> list:
        if not text or len(text.strip()) < 2:
            return []
        lang = detect_language(text)
        if lang == "en":
            return self._extract_english(text)
        if _has_significant_english(text):
            return self._extract_mixed(text, local_dict)
        return self._extract_chinese(text, local_dict)

    # ------------------------------------------------------------------ #
    #  Chinese pipeline                                                    #
    # ------------------------------------------------------------------ #

    def _extract_chinese(self, text: str, local_dict: Optional[dict] = None) -> list:
        tokens_info = self.tokenizer.process(text)
        if not tokens_info["unique_words"]:
            return []

        sentences = tokens_info["sentences"]
        para_type = _classify_paragraph(text, sentences)
        structural_words = self._get_structural_words(text, tokens_info, para_type)

        yake_features = self.feature_calculator.calculate(tokens_info)
        final_scores = self.scorer.combine(
            structural_words, yake_features, self.domain_words, local_dict
        )
        selector = self._make_selector(para_type)
        selected = selector.select(len(text), final_scores, tokens_info)
        logger.info(
            "[zh/%s] structural=%d | selected=%s",
            para_type, len(structural_words),
            [(k["text"], round(k["score"], 3)) for k in selected],
        )
        return selected

    def _get_structural_words(self, text: str, tokens_info: dict, para_type: str) -> dict[str, float]:
        jieba_words = set(tokens_info["unique_words"])

        if para_type == "very_short":
            candidates = {t["word"]: 0.6 for t in tokens_info["tokens"] if t["pos"] in _VERY_SHORT_POS}
            return candidates if candidates else {w: 0.6 for w in jieba_words}

        extra_roles = _SHORT_EXTRA_ROLES if para_type == "short" else set()
        structural_words = get_structural_words(tokens_info["sentences"], jieba_words, extra_roles=extra_roles)

        if structural_words is None or len(structural_words) < self.fallback_min:
            logger.debug(
                "[%s] dep parse yielded %s words, falling back to jieba",
                para_type, len(structural_words) if structural_words else "None",
            )
            return {w: 0.6 for w in jieba_words}

        return structural_words

    # ------------------------------------------------------------------ #
    #  English pipeline                                                    #
    # ------------------------------------------------------------------ #

    def _extract_english(self, text: str) -> list:
        sentences = split_english_sentences(text)
        para_type = _classify_paragraph(text, sentences)
        extra_dep = _SHORT_EXTRA_ROLES if para_type in ("short", "very_short") else set()
        structural = extract_english_keywords(text, extra_dep=extra_dep, stopwords=self.tokenizer.stopwords)
        if not structural:
            return []
        selector = self._make_selector(para_type)
        scored = sorted(structural.items(), key=lambda x: x[1], reverse=True)
        count = max(selector.min_per_sentence * len(sentences), int(len(text) * selector.base_ratio / 2), 3)
        selected = [{"text": w, "score": s} for w, s in scored[:count]]
        logger.info("[en/%s] selected=%s", para_type, [(k["text"], round(k["score"], 3)) for k in selected])
        return selected

    # ------------------------------------------------------------------ #
    #  Mixed pipeline                                                      #
    # ------------------------------------------------------------------ #

    def _extract_mixed(self, text: str, local_dict: Optional[dict] = None) -> list:
        zh_text, en_text = _split_mixed_text(text)

        zh_results = self._extract_chinese(zh_text, local_dict) if zh_text.strip() else []

        en_results: list[dict] = []
        if en_text.strip():
            en_kws = extract_english_keywords(en_text, stopwords=self.tokenizer.stopwords)
            en_results = sorted(
                [{"text": w, "score": s} for w, s in en_kws.items()],
                key=lambda x: x["score"], reverse=True,
            )

        # Merge: zh first, then en — dedup by lowercased text
        seen: set[str] = set()
        merged: list[dict] = []
        for kw in zh_results + en_results:
            key = kw["text"].lower()
            if key not in seen:
                seen.add(key)
                merged.append(kw)

        merged.sort(key=lambda x: x["score"], reverse=True)

        # Count cap based on full text length
        sentences = split_sentences(zh_text)
        para_type = _classify_paragraph(text, sentences)
        selector = self._make_selector(para_type)
        count = max(selector.min_per_sentence * len(sentences), int(len(text) * selector.base_ratio), 5)
        selected = merged[:count]

        logger.info(
            "[mixed/%s] zh=%d en=%d → selected=%s",
            para_type, len(zh_results), len(en_results),
            [(k["text"], round(k["score"], 3)) for k in selected],
        )
        return selected

    # ------------------------------------------------------------------ #
    #  Paragraph batch                                                     #
    # ------------------------------------------------------------------ #

    def extract_paragraphs(self, paragraphs: list[dict], local_dict: Optional[dict] = None) -> list[dict]:
        raw: list[tuple[str, list[str]]] = []
        word_para_count: dict[str, int] = {}

        for para in paragraphs:
            pid = para["id"]
            text = para.get("text", "").strip()
            if not text:
                raw.append((pid, []))
                continue
            kws = [kw["text"] for kw in self.extract(text, local_dict)]
            raw.append((pid, kws))
            for w in kws:
                word_para_count[w] = word_para_count.get(w, 0) + 1

        total = sum(1 for p in paragraphs if p.get("text", "").strip())
        global_words = {w for w, cnt in word_para_count.items() if total > 1 and cnt / total > 0.5}
        if global_words:
            logger.info("Cross-para dedup removed: %s", global_words)

        return [{"id": pid, "keywords": [w for w in kws if w not in global_words]} for pid, kws in raw]
