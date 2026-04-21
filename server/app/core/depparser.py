from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Dependency roles that indicate structural importance
KEEP_ROLES = {"nsubj", "dobj", "nsubjpass", "root", "attr", "pobj", "conj", "appos", "csubj"}

ROLE_WEIGHTS = {
    "nsubj":    1.0,
    "root":     1.0,
    "dobj":     0.9,
    "nsubjpass":0.9,
    "csubj":    0.8,
    "attr":     0.8,
    "pobj":     0.7,
    "conj":     0.7,
    "appos":    0.7,
}

_dep_model = None


def _get_model():
    global _dep_model
    if _dep_model is None:
        import hanlp
        logger.info("Loading HanLP dependency model...")
        _dep_model = hanlp.load(hanlp.pretrained.dep.CTB9_DEP_ELECTRA_SMALL)
        logger.info("HanLP model loaded.")
    return _dep_model


def get_structural_words(
    sentences: list[str],
    jieba_unique_words: set[str],
    extra_roles: set[str] = frozenset(),
) -> Optional[dict[str, float]]:
    """
    Parse sentences with HanLP and return words in structural positions.
    extra_roles: additional dep roles to accept (e.g. nmod, amod for short paragraphs).
    Returns None if parsing fails entirely.
    """
    if not sentences:
        return {}

    active_roles = KEEP_ROLES | extra_roles

    try:
        model = _get_model()
        results = model(sentences)
    except Exception as e:
        logger.warning("HanLP parsing failed: %s", e)
        return None

    structural: dict[str, float] = {}

    for sent_result in results:
        for token in sent_result:
            try:
                if isinstance(token, (list, tuple)):
                    word, deprel = str(token[1]), str(token[3])
                elif isinstance(token, dict):
                    word, deprel = str(token.get("form", "")), str(token.get("deprel", ""))
                else:
                    continue
            except (IndexError, KeyError):
                continue

            if deprel not in active_roles:
                continue
            if len(word) < 2:
                continue

            weight = ROLE_WEIGHTS.get(deprel, 0.6)
            if word not in structural or structural[word] < weight:
                structural[word] = weight

    return structural
