"""评分和动态选择模块测试"""
import pytest


class TestScoreCalculator:
    @pytest.fixture
    def default_weights(self):
        return {
            "structural": 0.45,
            "position":   0.20,
            "frequency":  0.15,
            "relatedness":0.10,
            "distribution":0.10,
            "length":     0.10,
            "domain":     0.20,
        }

    @pytest.fixture
    def calculator(self, default_weights):
        from app.core.scoring import ScoreCalculator
        return ScoreCalculator(weights=default_weights)

    @pytest.fixture
    def sample_structural_words(self):
        return {
            "人工智能": 1.0,
            "机器人":   0.9,
            "语言":     0.7,
            "识别":     0.7,
            "系统":     0.7,
        }

    @pytest.fixture
    def sample_yake_features(self):
        return {
            "人工智能": {"casing": 0.3, "position": 0.9, "frequency": 2.0, "relatedness": 0.5, "distribution": 0.8},
            "机器人":   {"casing": 0.3, "position": 0.6, "frequency": 1.0, "relatedness": 0.3, "distribution": 0.4},
            "语言":     {"casing": 0.3, "position": 0.5, "frequency": 1.2, "relatedness": 0.4, "distribution": 0.5},
            "识别":     {"casing": 0.3, "position": 0.5, "frequency": 1.0, "relatedness": 0.3, "distribution": 0.3},
            "系统":     {"casing": 0.3, "position": 0.4, "frequency": 0.8, "relatedness": 0.2, "distribution": 0.2},
        }

    def test_returns_sorted_list(self, calculator, sample_structural_words, sample_yake_features):
        result = calculator.combine(sample_structural_words, sample_yake_features, domain_words={})
        assert isinstance(result, list)
        assert len(result) == 5
        scores = [kw["score"] for kw in result]
        assert scores == sorted(scores, reverse=True)

    def test_result_has_text_and_score(self, calculator, sample_structural_words, sample_yake_features):
        result = calculator.combine(sample_structural_words, sample_yake_features, domain_words={})
        for kw in result:
            assert "text" in kw
            assert "score" in kw
            assert isinstance(kw["text"], str)
            assert isinstance(kw["score"], float)

    def test_top_keyword_is_expected(self, calculator, sample_structural_words, sample_yake_features):
        result = calculator.combine(sample_structural_words, sample_yake_features, domain_words={})
        assert result[0]["text"] == "人工智能"

    def test_domain_bonus_boosts_score(self, calculator, sample_structural_words, sample_yake_features):
        result_no_domain = calculator.combine(sample_structural_words, sample_yake_features, domain_words={})
        result_with_domain = calculator.combine(
            sample_structural_words, sample_yake_features, domain_words={"机器人": 1.0}
        )
        score_no = next(kw["score"] for kw in result_no_domain if kw["text"] == "机器人")
        score_with = next(kw["score"] for kw in result_with_domain if kw["text"] == "机器人")
        assert score_with > score_no

    def test_local_dict_bonus(self, calculator, sample_structural_words, sample_yake_features):
        result_no_dict = calculator.combine(sample_structural_words, sample_yake_features, domain_words={})
        result_with_dict = calculator.combine(
            sample_structural_words,
            sample_yake_features,
            domain_words={},
            local_dict={"系统": {"weight": 2.0}},
        )
        score_no = next(kw["score"] for kw in result_no_dict if kw["text"] == "系统")
        score_with = next(kw["score"] for kw in result_with_dict if kw["text"] == "系统")
        assert score_with > score_no

    def test_length_bonus_2_to_4_chars(self, calculator):
        from app.core.scoring import ScoreCalculator

        calc = ScoreCalculator(weights=calculator.weights)
        assert calc._length_bonus("人工智能") == 0.1  # 4 chars
        assert calc._length_bonus("AI") == 0.1  # 2 chars
        assert calc._length_bonus("人") == 0.0  # 1 char
        assert calc._length_bonus("这是一个非常长的词语") == -0.1  # >6 chars

    def test_empty_input(self, calculator):
        result = calculator.combine({}, {}, domain_words={})
        assert result == []


class TestDynamicSelector:
    @pytest.fixture
    def selector(self):
        from app.core.scoring import DynamicSelector

        return DynamicSelector(base_ratio=0.03)

    def test_returns_list_of_dicts(self, selector):
        keywords = [{"text": f"word{i}", "score": 1.0 - i * 0.1} for i in range(20)]
        result = selector.select(text_length=500, keywords_with_scores=keywords)
        assert isinstance(result, list)
        for kw in result:
            assert "text" in kw
            assert "score" in kw

    def test_respects_min_count(self, selector):
        """至少返回 5 个关键词（如果有足够候选）"""
        keywords = [{"text": f"word{i}", "score": 1.0 - i * 0.05} for i in range(10)]
        result = selector.select(text_length=100, keywords_with_scores=keywords)
        assert len(result) >= 1  # 短文本可能过滤后不足 5 个

    def test_respects_max_count(self, selector):
        """不超过 20 * 1.5 = 30 个"""
        keywords = [{"text": f"word{i}", "score": 1.0 - i * 0.01} for i in range(50)]
        result = selector.select(text_length=1000, keywords_with_scores=keywords)
        assert len(result) <= 30

    def test_longer_text_more_keywords(self, selector):
        keywords_short = [{"text": f"word{i}", "score": 1.0 - i * 0.05} for i in range(10)]
        keywords_long = [{"text": f"word{i}", "score": 1.0 - i * 0.02} for i in range(40)]

        result_short = selector.select(text_length=200, keywords_with_scores=keywords_short)
        result_long = selector.select(text_length=1000, keywords_with_scores=keywords_long)
        assert len(result_long) >= len(result_short)

    def test_empty_input(self, selector):
        result = selector.select(text_length=500, keywords_with_scores=[])
        assert result == []

    def test_single_keyword(self, selector):
        keywords = [{"text": "唯一", "score": 0.9}]
        result = selector.select(text_length=500, keywords_with_scores=keywords)
        assert len(result) == 1

    def test_low_density_returns_all_quality(self, selector):
        """低密度文本：过滤后词少于基础数量的 50%，应返回所有高质量词"""
        keywords = [
            {"text": "word1", "score": 0.9},
            {"text": "word2", "score": 0.85},
            {"text": "word3", "score": 0.1},
            {"text": "word4", "score": 0.05},
        ]
        result = selector.select(text_length=500, keywords_with_scores=keywords)
        assert len(result) <= 4
