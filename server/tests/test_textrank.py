"""TextRank 模块测试"""
import pytest

from tests.conftest import SAMPLE_TEXT_MEDIUM


class TestTextRankCalculator:
    @pytest.fixture
    def calculator(self):
        from app.core.textrank import TextRankCalculator

        return TextRankCalculator()

    @pytest.fixture
    def tokens_info(self):
        from app.core.utils import load_stopwords
        from app.core.tokenizer import Tokenizer

        tokenizer = Tokenizer(stopwords=load_stopwords())
        return tokenizer.process(SAMPLE_TEXT_MEDIUM)

    def test_returns_dict_of_scores(self, calculator, tokens_info):
        scores = calculator.calculate(tokens_info)
        assert isinstance(scores, dict)
        assert len(scores) > 0

    def test_scores_are_floats(self, calculator, tokens_info):
        scores = calculator.calculate(tokens_info)
        for word, score in scores.items():
            assert isinstance(score, float)

    def test_scores_normalized_0_to_1(self, calculator, tokens_info):
        scores = calculator.calculate(tokens_info)
        for word, score in scores.items():
            assert 0.0 <= score <= 1.0, f"{word} 的分数 {score} 不在 [0, 1] 范围内"

    def test_max_score_is_1(self, calculator, tokens_info):
        scores = calculator.calculate(tokens_info)
        assert max(scores.values()) == pytest.approx(1.0)

    def test_all_unique_words_have_scores(self, calculator, tokens_info):
        scores = calculator.calculate(tokens_info)
        for word in tokens_info["unique_words"]:
            assert word in scores, f"词 '{word}' 缺少 TextRank 分数"

    def test_high_frequency_words_rank_higher(self, calculator, tokens_info):
        """高频词（如"人工智能"）应该有较高的 TextRank 分数"""
        scores = calculator.calculate(tokens_info)
        if "人工智能" in scores:
            sorted_words = sorted(scores, key=scores.get, reverse=True)
            rank = sorted_words.index("人工智能")
            assert rank < len(sorted_words) // 2, "人工智能应该排在前半部分"

    def test_empty_tokens(self, calculator):
        empty_info = {
            "sentences": [],
            "tokens": [],
            "word_freq": {},
            "word_positions": {},
            "word_sentences": {},
            "unique_words": [],
        }
        scores = calculator.calculate(empty_info)
        assert scores == {}

    def test_single_word(self, calculator):
        single_info = {
            "sentences": ["测试句子"],
            "tokens": [{"word": "测试", "pos": "v", "position": 0, "sentence_idx": 0}],
            "word_freq": {"测试": 1},
            "word_positions": {"测试": 0},
            "word_sentences": {"测试": {0}},
            "unique_words": ["测试"],
        }
        scores = calculator.calculate(single_info)
        assert "测试" in scores

    def test_convergence(self, calculator, tokens_info):
        """使用不同的 max_iterations 应该得到相近的结果"""
        from app.core.textrank import TextRankCalculator

        calc_10 = TextRankCalculator(max_iterations=10)
        calc_100 = TextRankCalculator(max_iterations=100)

        scores_10 = calc_10.calculate(tokens_info)
        scores_100 = calc_100.calculate(tokens_info)

        for word in scores_10:
            assert abs(scores_10[word] - scores_100[word]) < 0.1, (
                f"{word}: iter10={scores_10[word]:.4f}, iter100={scores_100[word]:.4f}"
            )

    def test_custom_window_size(self, tokens_info):
        from app.core.textrank import TextRankCalculator

        calc_small = TextRankCalculator(window_size=2)
        calc_large = TextRankCalculator(window_size=10)

        scores_small = calc_small.calculate(tokens_info)
        scores_large = calc_large.calculate(tokens_info)

        assert len(scores_small) == len(scores_large)
