from __future__ import annotations

from collections import defaultdict


class TextRankCalculator:
    def __init__(
        self,
        window_size: int = 5,
        damping_factor: float = 0.85,
        max_iterations: int = 30,
        convergence_threshold: float = 0.0001,
    ):
        self.window_size = window_size
        self.damping_factor = damping_factor
        self.max_iterations = max_iterations
        self.convergence_threshold = convergence_threshold

    def calculate(self, tokens_info: dict) -> dict[str, float]:
        words = [t["word"] for t in tokens_info["tokens"]]
        unique_words = tokens_info["unique_words"]

        if not unique_words:
            return {}

        graph: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for i, word in enumerate(words):
            for j in range(i + 1, min(i + self.window_size, len(words))):
                neighbor = words[j]
                if word != neighbor:
                    graph[word][neighbor] += 1
                    graph[neighbor][word] += 1

        scores = {word: 1.0 for word in unique_words}

        for _ in range(self.max_iterations):
            new_scores: dict[str, float] = {}
            for word in unique_words:
                rank_sum = 0.0
                for neighbor, weight in graph[word].items():
                    out_weight_sum = sum(graph[neighbor].values())
                    if out_weight_sum > 0:
                        rank_sum += (weight / out_weight_sum) * scores.get(neighbor, 1.0)
                new_scores[word] = (1 - self.damping_factor) + self.damping_factor * rank_sum

            delta = sum(abs(new_scores[w] - scores[w]) for w in unique_words)
            scores = new_scores
            if delta < self.convergence_threshold:
                break

        max_score = max(scores.values()) if scores else 1.0
        if max_score > 0:
            scores = {w: s / max_score for w, s in scores.items()}

        return scores
