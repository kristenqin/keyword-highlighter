from __future__ import annotations

import statistics
from collections import defaultdict


class YAKEFeatureCalculator:
    def calculate(self, tokens_info: dict) -> dict[str, dict[str, float]]:
        tokens = tokens_info["tokens"]
        unique_words = tokens_info["unique_words"]

        if not unique_words:
            return {}

        text_length = max(
            (t["position"] for t in tokens), default=0
        ) + 1 if tokens else 1

        # Build word -> most common POS
        pos_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for t in tokens:
            pos_counts[t["word"]][t["pos"]] += 1
        word_pos = {w: max(counts, key=counts.get) for w, counts in pos_counts.items()}

        # Build left/right context maps
        words_seq = [t["word"] for t in tokens]
        left_ctx: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        right_ctx: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for i, word in enumerate(words_seq):
            if i > 0:
                left_ctx[word][words_seq[i - 1]] += 1
            if i < len(words_seq) - 1:
                right_ctx[word][words_seq[i + 1]] += 1

        word_freq = tokens_info["word_freq"]
        freqs = list(word_freq.values())
        mean_freq = statistics.mean(freqs) if freqs else 1.0
        std_freq = statistics.stdev(freqs) if len(freqs) > 1 else 0.0

        features: dict[str, dict[str, float]] = {}
        raw_relatedness: dict[str, float] = {}

        for word in unique_words:
            freq = word_freq.get(word, 1)
            pos = word_pos.get(word, "n")
            first_pos = tokens_info["word_positions"].get(word, 0)

            casing = self._casing_score(pos)
            position = self._position_score(first_pos, text_length)
            frequency = self._frequency_score(freq, mean_freq, std_freq)
            wl = sum(left_ctx[word].values()) / freq if freq > 0 else 0.0
            wr = sum(right_ctx[word].values()) / freq if freq > 0 else 0.0
            raw_rel = 1.0 + (wl + wr) * freq
            raw_relatedness[word] = raw_rel
            distribution = self._distribution_score(word, tokens_info)

            features[word] = {
                "casing": casing,
                "position": position,
                "frequency": frequency,
                "relatedness": raw_rel,  # normalized below
                "distribution": distribution,
            }

        # Normalize relatedness to [0, 1]
        if raw_relatedness:
            max_rel = max(raw_relatedness.values())
            min_rel = min(raw_relatedness.values())
            span = max_rel - min_rel if max_rel != min_rel else 1.0
            for word in unique_words:
                features[word]["relatedness"] = (raw_relatedness[word] - min_rel) / span

        return features

    def _casing_score(self, pos: str) -> float:
        if pos in ("nr", "ns", "nt"):
            return 1.0
        if pos == "nz":
            return 0.8
        return 0.3

    def _position_score(self, first_position: int, text_length: int) -> float:
        if text_length == 0:
            return 1.0
        score = 1.0 - (first_position / text_length)
        if first_position < 100:
            score = min(1.0, score * 1.5)
        return max(0.0, min(1.0, score))

    def _frequency_score(self, freq: int, mean_freq: float, std_freq: float) -> float:
        denominator = mean_freq + std_freq
        if denominator == 0:
            return 1.0
        return min(freq / denominator, 3.0)

    def _distribution_score(self, word: str, tokens_info: dict) -> float:
        total = len(tokens_info["sentences"])
        if total == 0:
            return 0.0
        count = len(tokens_info["word_sentences"].get(word, set()))
        return count / total
