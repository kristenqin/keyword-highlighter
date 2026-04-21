from __future__ import annotations

import logging
from typing import Optional

import jieba

from app.core.utils import load_stopwords, load_domain_words
from app.core.tokenizer import Tokenizer
from app.core.depparser import get_structural_words, KEEP_ROLES
from app.core.features import YAKEFeatureCalculator
from app.core.scoring import ScoreCalculator, DynamicSelector, DEFAULT_WEIGHTS

logger = logging.getLogger(__name__)

jieba.initialize()

# POS tags allowed for very-short fallback (broader than VALID_POS)
_VERY_SHORT_POS = {"n", "nr", "ns", "nt", "nz", "vn", "v", "a", "an", "i", "j", "l"}

# Extra dep roles unlocked for short paragraphs
_SHORT_EXTRA_ROLES = {"nmod", "amod"}

_DEFAULT_CONFIG = {
    "base_ratio": 0.03,
    "min_per_sentence": 2,
    "weights": DEFAULT_WEIGHTS,
    "fallback_min_structural": 5,
}


def _classify_paragraph(text: str, sentences: list[str]) -> str:
    """Return 'long', 'short', or 'very_short'."""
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
            "[%s] structural=%d | selected=%s",
            para_type,
            len(structural_words),
            [(k["text"], round(k["score"], 3)) for k in selected],
        )
        return selected

    def _get_structural_words(
        self, text: str, tokens_info: dict, para_type: str
    ) -> dict[str, float]:
        sentences = tokens_info["sentences"]
        jieba_words = set(tokens_info["unique_words"])

        # Very short: skip dep parsing, use all noun-like words equally
        if para_type == "very_short":
            candidates = {
                t["word"]: 0.6
                for t in tokens_info["tokens"]
                if t["pos"] in _VERY_SHORT_POS
            }
            if candidates:
                return candidates
            return {w: 0.6 for w in jieba_words}

        # Short / long: use HanLP dep parsing
        extra_roles = _SHORT_EXTRA_ROLES if para_type == "short" else set()
        structural_words = get_structural_words(sentences, jieba_words, extra_roles=extra_roles)

        if structural_words is None or len(structural_words) < self.fallback_min:
            logger.debug(
                "[%s] dep parse yielded %s words, falling back to jieba",
                para_type,
                len(structural_words) if structural_words else "None",
            )
            return {w: 0.6 for w in jieba_words}

        return structural_words

    def extract_paragraphs(
        self,
        paragraphs: list[dict],
        local_dict: Optional[dict] = None,
    ) -> list[dict]:
        """
        Analyze a list of {id, text} paragraphs.
        Returns [{id, keywords}] with cross-paragraph deduplication applied.
        """
        results: list[dict] = []
        word_para_count: dict[str, int] = {}

        raw: list[tuple[str, list[str]]] = []
        for para in paragraphs:
            pid = para["id"]
            text = para.get("text", "").strip()
            if not text:
                results.append({"id": pid, "keywords": []})
                raw.append((pid, []))
                continue
            kws = [kw["text"] for kw in self.extract(text, local_dict)]
            raw.append((pid, kws))
            for w in kws:
                word_para_count[w] = word_para_count.get(w, 0) + 1

        # Cross-paragraph deduplication: remove words in >50% of paragraphs
        total = len([p for p in paragraphs if p.get("text", "").strip()])
        global_words = {
            w for w, cnt in word_para_count.items()
            if total > 1 and cnt / total > 0.5
        }
        if global_words:
            logger.info("Cross-para dedup removed: %s", global_words)

        for pid, kws in raw:
            results.append({"id": pid, "keywords": [w for w in kws if w not in global_words]})

        return results
