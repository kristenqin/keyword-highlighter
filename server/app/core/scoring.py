from __future__ import annotations

from typing import Optional

DEFAULT_WEIGHTS = {
    "textrank": 0.40,
    "position": 0.20,
    "frequency": 0.15,
    "relatedness": 0.15,
    "distribution": 0.10,
    "length": 0.1,
    "domain": 0.2,
}


class ScoreCalculator:
    def __init__(self, weights: Optional[dict] = None):
        self.weights = weights or DEFAULT_WEIGHTS

    def combine(
        self,
        textrank_scores: dict,
        yake_features: dict,
        domain_words: dict,
        local_dict: Optional[dict] = None,
    ) -> list:
        results = []
        all_words = set(textrank_scores) | set(yake_features)

        for word in all_words:
            tr = textrank_scores.get(word, 0.0)
            feat = yake_features.get(word, {})

            score = (
                self.weights["textrank"] * tr
                + self.weights["position"] * feat.get("position", 0.0)
                + self.weights["frequency"] * feat.get("frequency", 0.0)
                + self.weights["relatedness"] * feat.get("relatedness", 0.0)
                + self.weights["distribution"] * feat.get("distribution", 0.0)
                + self.weights["length"] * self._length_bonus(word)
                + self.weights["domain"] * self._domain_bonus(word, domain_words, local_dict)
            )
            results.append({"text": word, "score": score})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results

    def _length_bonus(self, word: str) -> float:
        n = len(word)
        if 2 <= n <= 4:
            return 0.1
        if n > 6:
            return -0.1
        return 0.0

    def _domain_bonus(self, word: str, domain_words: dict, local_dict: dict | None) -> float:
        bonus = 0.0
        if word in domain_words:
            bonus += 0.2
        if local_dict and word in local_dict:
            weight = local_dict[word].get("weight", 1.0) if isinstance(local_dict[word], dict) else 1.0
            bonus += weight * 0.3
        return bonus


class DynamicSelector:
    def __init__(self, base_ratio: float = 0.03):
        self.base_ratio = base_ratio

    def select(self, text_length: int, keywords_with_scores: list[dict]) -> list[dict]:
        if not keywords_with_scores:
            return []

        base_count = max(5, min(20, int(text_length * self.base_ratio)))

        scores = sorted([kw["score"] for kw in keywords_with_scores])
        threshold_idx = int(len(scores) * 0.67)
        threshold = scores[min(threshold_idx, len(scores) - 1)]

        filtered = [kw for kw in keywords_with_scores if kw["score"] >= threshold]

        if len(filtered) < base_count * 0.5:
            return filtered
        if len(filtered) > base_count * 1.5:
            return filtered[: int(base_count * 1.5)]
        return filtered[:base_count]
