"""KeywordExtractor 集成测试"""
import time

import pytest

from tests.conftest import (
    SAMPLE_TEXT_MEDIUM,
    SAMPLE_TEXT_LONG,
    SAMPLE_TEXT_SHORT,
    SAMPLE_TEXT_NEWS,
    SAMPLE_TEXT_TECH_BLOG,
)


@pytest.fixture(scope="module")
def extractor():
    from app.core.keyword_extractor import KeywordExtractor

    return KeywordExtractor()


class TestExtractBasic:
    def test_returns_list(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM)
        assert isinstance(result, list)

    def test_result_items_have_text_and_score(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM)
        assert len(result) > 0
        for kw in result:
            assert "text" in kw
            assert "score" in kw

    def test_sorted_descending(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM)
        scores = [kw["score"] for kw in result]
        assert scores == sorted(scores, reverse=True)

    def test_ai_text_contains_expected_keywords(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM)
        texts = [kw["text"] for kw in result]
        expected_any = {"人工智能", "智能", "机器人", "语言识别", "图像识别", "自然语言处理"}
        found = set(texts) & expected_any
        assert len(found) > 0, f"未找到预期关键词，实际: {texts[:10]}"

    def test_top_keyword_is_relevant(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM)
        assert len(result) > 0
        top_word = result[0]["text"]
        assert len(top_word) >= 2


class TestExtractDynamicCount:
    def test_short_text_fewer_keywords(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_SHORT)
        assert len(result) <= 5

    def test_long_text_more_keywords(self, extractor):
        result_medium = extractor.extract(SAMPLE_TEXT_MEDIUM)
        result_long = extractor.extract(SAMPLE_TEXT_LONG)
        assert len(result_long) >= len(result_medium)

    def test_count_within_bounds(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_LONG)
        assert 1 <= len(result) <= 30


class TestExtractEdgeCases:
    def test_empty_text_returns_empty(self, extractor):
        result = extractor.extract("")
        assert result == []

    def test_too_short_text_returns_empty(self, extractor):
        result = extractor.extract("短")
        assert result == []

    def test_pure_stopwords_returns_empty(self, extractor):
        # 纯单字虚词，分词后全部被过滤（单字 + 停用词）
        result = extractor.extract("的了是在我有和就不都一上也很到要去你会着好这那")
        assert len(result) == 0

    def test_repeated_text(self, extractor):
        text = "机器学习" * 50
        result = extractor.extract(text)
        assert len(result) >= 1


class TestExtractWithLocalDict:
    def test_local_dict_boosts_ranking(self, extractor):
        local_dict = {"机器人": {"weight": 3.0}}
        result_no_dict = extractor.extract(SAMPLE_TEXT_MEDIUM)
        result_with_dict = extractor.extract(SAMPLE_TEXT_MEDIUM, local_dict=local_dict)

        texts_no = [kw["text"] for kw in result_no_dict]
        texts_with = [kw["text"] for kw in result_with_dict]

        if "机器人" in texts_no and "机器人" in texts_with:
            rank_no = texts_no.index("机器人")
            rank_with = texts_with.index("机器人")
            assert rank_with <= rank_no

    def test_none_local_dict(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_MEDIUM, local_dict=None)
        assert isinstance(result, list)
        assert len(result) > 0


class TestExtractDomains:
    def test_news_text(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_NEWS)
        texts = [kw["text"] for kw in result]
        expected_any = {"经济", "政策", "发展", "会议", "国务院", "财政", "货币"}
        found = set(texts) & expected_any
        assert len(found) > 0, f"新闻文本未找到预期词，实际: {texts[:10]}"

    def test_tech_blog_text(self, extractor):
        result = extractor.extract(SAMPLE_TEXT_TECH_BLOG)
        texts = [kw["text"] for kw in result]
        expected_any = {"微服务", "架构", "通信", "消息队列", "服务", "性能"}
        found = set(texts) & expected_any
        assert len(found) > 0, f"技术博客未找到预期词，实际: {texts[:10]}"


class TestExtractPerformance:
    def test_medium_text_under_2_seconds(self, extractor):
        start = time.time()
        extractor.extract(SAMPLE_TEXT_MEDIUM)
        elapsed = time.time() - start
        assert elapsed < 2.0, f"中等文本处理超时: {elapsed:.2f}s"

    def test_long_text_under_2_seconds(self, extractor):
        start = time.time()
        extractor.extract(SAMPLE_TEXT_LONG)
        elapsed = time.time() - start
        assert elapsed < 2.0, f"长文本处理超时: {elapsed:.2f}s"
