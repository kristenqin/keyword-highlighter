"""utils 模块测试"""
import os
import tempfile

import pytest


class TestLoadStopwords:
    def test_returns_nonempty_set(self):
        from app.core.utils import load_stopwords

        stopwords = load_stopwords()
        assert isinstance(stopwords, set)
        assert len(stopwords) > 100

    def test_contains_common_stopwords(self):
        from app.core.utils import load_stopwords

        stopwords = load_stopwords()
        for word in ["的", "了", "是", "在", "我", "有", "和", "就", "不", "人"]:
            assert word in stopwords, f"缺少常见停用词: {word}"

    def test_no_comment_lines(self):
        from app.core.utils import load_stopwords

        stopwords = load_stopwords()
        for word in stopwords:
            assert not word.startswith("#")

    def test_no_empty_strings(self):
        from app.core.utils import load_stopwords

        stopwords = load_stopwords()
        assert "" not in stopwords

    def test_custom_path(self):
        from app.core.utils import load_stopwords

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("# comment\n测试\n停用词\n\n")
            f.flush()
            result = load_stopwords(f.name)

        os.unlink(f.name)
        assert result == {"测试", "停用词"}


class TestLoadDomainWords:
    def test_returns_dict(self):
        from app.core.utils import load_domain_words

        domain_words = load_domain_words()
        assert isinstance(domain_words, dict)

    def test_parses_weight(self):
        from app.core.utils import load_domain_words

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("机器学习 2.0\n深度学习\n# comment\n")
            f.flush()
            result = load_domain_words(f.name)

        os.unlink(f.name)
        assert result["机器学习"] == 2.0
        assert result["深度学习"] == 1.0
        assert "#" not in str(list(result.keys()))


class TestSplitSentences:
    def test_chinese_punctuation(self):
        from app.core.utils import split_sentences

        text = "第一句。第二句！第三句？第四句；"
        sentences = split_sentences(text)
        assert len(sentences) == 4

    def test_mixed_punctuation(self):
        from app.core.utils import split_sentences

        text = "中文句子。English sentence. 混合内容！"
        sentences = split_sentences(text)
        assert len(sentences) >= 2

    def test_no_empty_sentences(self):
        from app.core.utils import split_sentences

        text = "句子一。。。句子二！！"
        sentences = split_sentences(text)
        for s in sentences:
            assert len(s.strip()) > 0

    def test_newline_as_separator(self):
        from app.core.utils import split_sentences

        text = "第一段\n第二段\n第三段"
        sentences = split_sentences(text)
        assert len(sentences) == 3

    def test_single_sentence(self):
        from app.core.utils import split_sentences

        text = "这是一个没有句号的句子"
        sentences = split_sentences(text)
        assert len(sentences) == 1
        assert sentences[0] == text
