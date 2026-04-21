from __future__ import annotations

import os
import re
from typing import Optional

_stopwords_cache: Optional[set] = None
_domain_words_cache: Optional[dict] = None

_DEFAULT_STOPWORDS = os.path.join(os.path.dirname(__file__), "..", "dicts", "stopwords.txt")
_DEFAULT_DOMAIN_WORDS = os.path.join(os.path.dirname(__file__), "..", "dicts", "domain_words.txt")


def load_stopwords(path: str = _DEFAULT_STOPWORDS) -> set[str]:
    global _stopwords_cache
    if _stopwords_cache is not None and path == _DEFAULT_STOPWORDS:
        return _stopwords_cache

    result: set[str] = set()
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                word = line.strip()
                if word and not word.startswith("#"):
                    result.add(word)
    except FileNotFoundError:
        pass

    if path == _DEFAULT_STOPWORDS:
        _stopwords_cache = result
    return result


def load_domain_words(path: str = _DEFAULT_DOMAIN_WORDS) -> dict[str, float]:
    global _domain_words_cache
    if _domain_words_cache is not None and path == _DEFAULT_DOMAIN_WORDS:
        return _domain_words_cache

    result: dict[str, float] = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split()
                if len(parts) == 1:
                    result[parts[0]] = 1.0
                elif len(parts) >= 2:
                    try:
                        result[parts[0]] = float(parts[1])
                    except ValueError:
                        result[parts[0]] = 1.0
    except FileNotFoundError:
        pass

    if path == _DEFAULT_DOMAIN_WORDS:
        _domain_words_cache = result
    return result


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"[。！？；\n]+", text)
    return [p.strip() for p in parts if p.strip()]


def detect_language(text: str) -> str:
    """Return 'zh' if >10% of chars are Chinese, else 'en'."""
    if not text:
        return "en"
    chinese_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    return "zh" if chinese_chars / len(text) > 0.10 else "en"
