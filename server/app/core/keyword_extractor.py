from __future__ import annotations

from typing import Optional

import jieba

from app.core.utils import load_stopwords, load_domain_words
from app.core.tokenizer import Tokenizer
from app.core.textrank import TextRankCalculator
from app.core.features import YAKEFeatureCalculator
from app.core.scoring import ScoreCalculator, DynamicSelector, DEFAULT_WEIGHTS

jieba.initialize()

_DEFAULT_CONFIG = {
    "window_size": 5,
    "damping_factor": 0.85,
    "max_iterations": 30,
    "base_ratio": 0.03,
    "weights": DEFAULT_WEIGHTS,
}


class KeywordExtractor:
    def __init__(self, config: Optional[dict] = None):
        cfg = {**_DEFAULT_CONFIG, **(config or {})}
        stopwords = load_stopwords()
        self.tokenizer = Tokenizer(stopwords=stopwords)
        self.textrank = TextRankCalculator(
            window_size=cfg["window_size"],
            damping_factor=cfg["damping_factor"],
            max_iterations=cfg["max_iterations"],
        )
        self.feature_calculator = YAKEFeatureCalculator()
        self.scorer = ScoreCalculator(weights=cfg["weights"])
        self.selector = DynamicSelector(base_ratio=cfg["base_ratio"])
        self.domain_words = load_domain_words()

    def extract(self, text: str, local_dict: Optional[dict] = None) -> list:
        if not text or len(text.strip()) < 2:
            return []

        tokens_info = self.tokenizer.process(text)
        if not tokens_info["unique_words"]:
            return []

        textrank_scores = self.textrank.calculate(tokens_info)
        yake_features = self.feature_calculator.calculate(tokens_info)
        final_scores = self.scorer.combine(
            textrank_scores, yake_features, self.domain_words, local_dict
        )
        return self.selector.select(len(text), final_scores)
