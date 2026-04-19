"""YAKE 特征计算模块测试"""
import pytest

from tests.conftest import SAMPLE_TEXT_MEDIUM, SAMPLE_TEXT_LONG


class TestYAKEFeatureCalculator:
    @pytest.fixture
    def calculator(self):
        from app.core.features import YAKEFeatureCalculator

        return YAKEFeatureCalculator()

    @pytest.fixture
    def tokens_info(self):
        from app.core.utils import load_stopwords
        from app.core.tokenizer import Tokenizer

        tokenizer = Tokenizer(stopwords=load_stopwords())
        return tokenizer.process(SAMPLE_TEXT_MEDIUM)

    @pytest.fixture
    def tokens_info_long(self):
        from app.core.utils import load_stopwords
        from app.core.tokenizer import Tokenizer

        tokenizer = Tokenizer(stopwords=load_stopwords())
        return tokenizer.process(SAMPLE_TEXT_LONG)

    def test_returns_features_for_all_words(self, calculator, tokens_info):
        features = calculator.calculate(tokens_info)
        assert isinstance(features, dict)
        for word in tokens_info["unique_words"]:
            assert word in features, f"词 '{word}' 缺少特征"

    def test_feature_dimensions(self, calculator, tokens_info):
        """每个词应该有 5 个特征维度"""
        features = calculator.calculate(tokens_info)
        expected_keys = {"casing", "position", "frequency", "relatedness", "distribution"}
        for word, feat in features.items():
            assert set(feat.keys()) == expected_keys, f"词 '{word}' 特征维度不完整: {feat.keys()}"

    def test_all_features_are_floats(self, calculator, tokens_info):
        features = calculator.calculate(tokens_info)
        for word, feat in features.items():
            for key, value in feat.items():
                assert isinstance(value, (int, float)), f"{word}.{key} = {value} 不是数值"

    def test_casing_proper_nouns_higher(self, calculator):
        """专有名词（nr/ns/nt）应该有更高的 casing 分数"""
        tokens_info = {
            "sentences": ["北京是中国的首都"],
            "tokens": [
                {"word": "北京", "pos": "ns", "position": 0, "sentence_idx": 0},
                {"word": "中国", "pos": "ns", "position": 3, "sentence_idx": 0},
                {"word": "首都", "pos": "n", "position": 6, "sentence_idx": 0},
            ],
            "word_freq": {"北京": 1, "中国": 1, "首都": 1},
            "word_positions": {"北京": 0, "中国": 3, "首都": 6},
            "word_sentences": {"北京": {0}, "中国": {0}, "首都": {0}},
            "unique_words": ["北京", "中国", "首都"],
        }
        features = calculator.calculate(tokens_info)
        assert features["北京"]["casing"] > features["首都"]["casing"]

    def test_position_earlier_words_higher(self, calculator, tokens_info):
        """靠前出现的词应该有更高的 position 分数"""
        features = calculator.calculate(tokens_info)
        positions = tokens_info["word_positions"]
        words_by_pos = sorted(positions.keys(), key=lambda w: positions[w])
        if len(words_by_pos) >= 2:
            first_word = words_by_pos[0]
            last_word = words_by_pos[-1]
            assert features[first_word]["position"] >= features[last_word]["position"]

    def test_distribution_multi_sentence_higher(self, calculator, tokens_info):
        """出现在多个句子中的词应该有更高的 distribution 分数"""
        features = calculator.calculate(tokens_info)
        word_sentences = tokens_info["word_sentences"]

        multi_sent_words = [w for w, sents in word_sentences.items() if len(sents) > 1]
        single_sent_words = [w for w, sents in word_sentences.items() if len(sents) == 1]

        if multi_sent_words and single_sent_words:
            avg_multi = sum(features[w]["distribution"] for w in multi_sent_words) / len(multi_sent_words)
            avg_single = sum(features[w]["distribution"] for w in single_sent_words) / len(single_sent_words)
            assert avg_multi > avg_single

    def test_frequency_scores_bounded(self, calculator, tokens_info):
        """频率分数应该被截断在合理范围内"""
        features = calculator.calculate(tokens_info)
        for word, feat in features.items():
            assert feat["frequency"] >= 0.0
            assert feat["frequency"] <= 3.0

    def test_empty_tokens(self, calculator):
        empty_info = {
            "sentences": [],
            "tokens": [],
            "word_freq": {},
            "word_positions": {},
            "word_sentences": {},
            "unique_words": [],
        }
        features = calculator.calculate(empty_info)
        assert features == {}

    def test_long_text_features(self, calculator, tokens_info_long):
        """长文本也应该正常计算特征"""
        features = calculator.calculate(tokens_info_long)
        assert len(features) > 10
        for word, feat in features.items():
            for key, value in feat.items():
                assert value is not None
