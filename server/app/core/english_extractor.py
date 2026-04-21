from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# spaCy dep roles to keep (mirrors Chinese dep parser strategy)
_KEEP_DEP = {"nsubj", "dobj", "nsubjpass", "root", "attr", "pobj", "conj", "appos", "csubj"}
_SHORT_EXTRA_DEP = {"nmod", "amod", "compound"}

_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        import spacy
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def _is_content_token(token) -> bool:
    return (
        not token.is_stop
        and not token.is_punct
        and not token.is_space
        and len(token.text) >= 2
        and token.pos_ in {"NOUN", "PROPN", "VERB", "ADJ"}
    )


def extract_english_keywords(
    text: str,
    extra_dep: Optional[set] = None,
    stopwords: Optional[set] = None,
) -> dict[str, float]:
    """
    Returns {word: weight} for English text using spaCy dep roles + noun chunks.
    Noun chunks get a bonus weight (0.9) to surface multi-word phrases.
    """
    try:
        nlp = _get_nlp()
    except Exception as e:
        logger.warning("spaCy unavailable: %s", e)
        return {}

    doc = nlp(text)
    active_dep = _KEEP_DEP | (extra_dep or set())
    sw = stopwords or set()
    result: dict[str, float] = {}

    # Single-token dep role filtering
    for token in doc:
        if token.dep_ not in active_dep:
            continue
        if not _is_content_token(token):
            continue
        word = token.lemma_.lower()
        if word in sw or len(word) < 2:
            continue
        from app.core.depparser import ROLE_WEIGHTS
        weight = ROLE_WEIGHTS.get(token.dep_, 0.7)
        result[word] = max(result.get(word, 0), weight)

    # Noun chunks: multi-word phrases like "machine learning", "neural network"
    for chunk in doc.noun_chunks:
        phrase = chunk.text.lower().strip()
        if len(phrase) < 3:
            continue
        # Filter chunks that are purely stopwords
        words = phrase.split()
        content_words = [w for w in words if w not in sw and len(w) >= 2]
        if not content_words:
            continue
        # Multi-word chunks get a higher base weight
        weight = 0.9 if len(words) > 1 else 0.75
        result[phrase] = max(result.get(phrase, 0), weight)

    return result


def split_english_sentences(text: str) -> list[str]:
    try:
        nlp = _get_nlp()
        doc = nlp(text)
        return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    except Exception:
        import re
        return [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
