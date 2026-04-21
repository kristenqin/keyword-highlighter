from __future__ import annotations

import jieba
import jieba.posseg as pseg
from typing import Optional

from app.core.utils import split_sentences

VALID_POS = {"n", "nr", "ns", "nt", "nz", "vn", "a", "ad", "an", "i", "j", "l", "eng"}

jieba.initialize()


class Tokenizer:
    def __init__(self, stopwords: set, user_dict_path: Optional[str] = None):
        self.stopwords = stopwords
        if user_dict_path:
            try:
                jieba.load_userdict(user_dict_path)
            except Exception:
                pass

    def process(self, text: str) -> dict:
        sentences = split_sentences(text)
        tokens: list[dict] = []
        word_freq: dict[str, int] = {}
        word_positions: dict[str, int] = {}
        word_sentences: dict[str, set] = {}
        char_offset = 0

        for sent_idx, sentence in enumerate(sentences):
            for word, pos in pseg.cut(sentence):
                if (
                    pos in VALID_POS
                    and word not in self.stopwords
                    and len(word) >= 2
                ):
                    position = text.find(word, char_offset)
                    if position == -1:
                        position = char_offset

                    tokens.append({
                        "word": word,
                        "pos": pos,
                        "position": position,
                        "sentence_idx": sent_idx,
                    })

                    word_freq[word] = word_freq.get(word, 0) + 1
                    if word not in word_positions:
                        word_positions[word] = position
                    if word not in word_sentences:
                        word_sentences[word] = set()
                    word_sentences[word].add(sent_idx)

            char_offset += len(sentence) + 1  # +1 for the separator

        seen: set[str] = set()
        unique_words: list[str] = []
        for t in tokens:
            if t["word"] not in seen:
                seen.add(t["word"])
                unique_words.append(t["word"])

        return {
            "sentences": sentences,
            "tokens": tokens,
            "word_freq": word_freq,
            "word_positions": word_positions,
            "word_sentences": word_sentences,
            "unique_words": unique_words,
        }
