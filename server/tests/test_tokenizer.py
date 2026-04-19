"""tokenizer 模块测试"""
import pytest

from tests.conftest import (
    SAMPLE_TEXT_MEDIUM,
    SAMPLE_TEXT_SHORT,
)


class TestTokenizerProcess:
    @pytest.fixture
    def tokenizer(self):
        from app.core.utils import load_stopwords
        from app.core.tokenizer import Tokenizer

        return Tokenizer(stopwords=load_stopwords())

    def test_returns_expected_structure(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert "sentences" in result
        assert "tokens" in result
        assert "word_freq" in result
        assert "word_positions" in result
        assert "word_sentences" in result
        assert "unique_words" in result

    def test_sentences_are_split(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert len(result["sentences"]) > 1

    def test_tokens_have_required_fields(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert len(result["tokens"]) > 0
        for token in result["tokens"]:
            assert "word" in token
            assert "pos" in token
            assert "position" in token
            assert "sentence_idx" in token

    def test_stopwords_filtered(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        words = [t["word"] for t in result["tokens"]]
        stopwords = {"的", "了", "是", "在", "它", "和", "但"}
        for sw in stopwords:
            assert sw not in words, f"停用词未被过滤: {sw}"

    def test_single_char_filtered(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        for token in result["tokens"]:
            assert len(token["word"]) >= 2, f"单字词未被过滤: {token['word']}"

    def test_pos_filtering(self, tokenizer):
        """只保留名词、动词、形容词等有意义的词性"""
        valid_pos = {"n", "nr", "ns", "nt", "nz", "v", "vn", "a", "ad", "an", "i", "j", "l"}
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        for token in result["tokens"]:
            assert token["pos"] in valid_pos, f"词性 {token['pos']} 不在允许列表中: {token['word']}"

    def test_word_freq_counts(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert isinstance(result["word_freq"], dict)
        for word, freq in result["word_freq"].items():
            assert freq > 0
            assert isinstance(freq, int)

    def test_word_positions_are_first_occurrence(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert isinstance(result["word_positions"], dict)
        for word, pos in result["word_positions"].items():
            assert pos >= 0

    def test_word_sentences_tracks_distribution(self, tokenizer):
        """人工智能在多个句子中出现，应该有多个 sentence_idx"""
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        if "人工智能" in result["word_sentences"]:
            assert len(result["word_sentences"]["人工智能"]) > 1

    def test_unique_words_no_duplicates(self, tokenizer):
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        assert len(result["unique_words"]) == len(set(result["unique_words"]))

    def test_empty_text(self, tokenizer):
        result = tokenizer.process("")
        assert len(result["tokens"]) == 0
        assert len(result["unique_words"]) == 0

    def test_pure_punctuation(self, tokenizer):
        result = tokenizer.process("，。！？；：""''")
        assert len(result["tokens"]) == 0

    def test_contains_expected_keywords(self, tokenizer):
        """中等长度的 AI 文本应该包含核心词汇"""
        result = tokenizer.process(SAMPLE_TEXT_MEDIUM)
        words = set(result["unique_words"])
        expected_any = {"人工智能", "智能", "机器人", "机器", "语言", "识别"}
        found = words & expected_any
        assert len(found) > 0, f"未找到任何预期词汇，实际词汇: {words}"
