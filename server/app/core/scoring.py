from __future__ import annotations

from typing import Optional

DEFAULT_WEIGHTS = {
    "structural":  0.45,
    "position":    0.20,
    "frequency":   0.15,
    "relatedness": 0.10,
    "distribution":0.10,
    "length":      0.10,
    "domain":      0.20,
}


class ScoreCalculator:
    def __init__(self, weights: Optional[dict] = None):
        self.weights = weights or DEFAULT_WEIGHTS

    def combine(
        self,
        structural_words: dict,
        yake_features: dict,
        domain_words: dict,
        local_dict: Optional[dict] = None,
    ) -> list:
        results = []

        for word, role_weight in structural_words.items():
            feat = yake_features.get(word, {})

            score = (
                self.weights["structural"] * role_weight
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
    def __init__(self, base_ratio: float = 0.03, min_per_sentence: int = 3):
        self.base_ratio = base_ratio
        self.min_per_sentence = min_per_sentence

    def select(self, text_length: int, keywords_with_scores: list, tokens_info: dict = None) -> list:
        if not keywords_with_scores:
            return []

        if tokens_info:
            keywords_with_scores = self._apply_ubiquity_penalty(keywords_with_scores, tokens_info)

        base_count = max(5, min(20, int(text_length * self.base_ratio)))

        scores = sorted([kw["score"] for kw in keywords_with_scores])
        threshold_idx = int(len(scores) * 0.67)
        threshold = scores[min(threshold_idx, len(scores) - 1)]

        selected = [kw for kw in keywords_with_scores if kw["score"] >= threshold]

        if len(selected) < base_count * 0.5:
            pass  # 低密度：保留所有高质量词
        elif len(selected) > base_count * 1.5:
            selected = selected[: int(base_count * 1.5)]
        else:
            selected = selected[:base_count]

        # 句子密度补偿
        if tokens_info and self.min_per_sentence > 0:
            selected = self._compensate_sentences(selected, keywords_with_scores, tokens_info)

        return selected

    def _apply_ubiquity_penalty(self, keywords: list, tokens_info: dict) -> list:
        sentences = tokens_info.get("sentences", [])
        word_sentences = tokens_info.get("word_sentences", {})
        n_sentences = len(sentences)
        if n_sentences == 0:
            return keywords

        result = []
        for kw in keywords:
            word = kw["text"]
            ubiquity = len(word_sentences.get(word, set())) / n_sentences
            if ubiquity > 0.4:
                # linear penalty: 40%→no penalty, 100%→90% reduction
                penalty = max(0.1, 1.0 - (ubiquity - 0.4) * 1.5)
                result.append({"text": word, "score": kw["score"] * penalty})
            else:
                result.append(kw)
        return result

    def _compensate_sentences(self, selected: list, all_candidates: list, tokens_info: dict) -> list:
        selected_words = {kw["text"] for kw in selected}
        score_map = {kw["text"]: kw["score"] for kw in all_candidates}

        # 统计每个句子已选中的词数
        sentences = tokens_info.get("sentences", [])
        word_sentences = tokens_info.get("word_sentences", {})

        # 构建句子 -> 该句所有候选词（按分数排序）
        sentence_candidates: dict[int, list] = {i: [] for i in range(len(sentences))}
        for kw in all_candidates:
            word = kw["text"]
            for sent_idx in word_sentences.get(word, set()):
                sentence_candidates[sent_idx].append(word)

        extra: list[dict] = []
        for sent_idx in range(len(sentences)):
            words_in_sent = sentence_candidates[sent_idx]
            already_selected = sum(1 for w in words_in_sent if w in selected_words)
            needed = self.min_per_sentence - already_selected

            if needed <= 0:
                continue

            # 从该句未选中的词里，按分数补充
            candidates = sorted(
                [w for w in words_in_sent if w not in selected_words],
                key=lambda w: score_map.get(w, 0.0),
                reverse=True,
            )
            for word in candidates[:needed]:
                extra.append({"text": word, "score": score_map[word]})
                selected_words.add(word)

        if extra:
            combined = selected + extra
            combined.sort(key=lambda x: x["score"], reverse=True)
            return combined

        return selected
