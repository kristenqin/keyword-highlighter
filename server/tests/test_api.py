"""API 端点测试"""
import pytest
from fastapi.testclient import TestClient

from tests.conftest import (
    SAMPLE_TEXT_MEDIUM,
    SAMPLE_TEXT_LONG,
    SAMPLE_TEXT_NEWS,
    SAMPLE_TEXT_TECH_BLOG,
)


@pytest.fixture(scope="module")
def client():
    from main import app

    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_response_body(self, client):
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"


class TestAnalyzeEndpoint:
    def test_returns_200(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        assert response.status_code == 200

    def test_response_has_keywords(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        data = response.json()
        assert "keywords" in data
        assert isinstance(data["keywords"], list)

    def test_keywords_are_strings(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        data = response.json()
        for kw in data["keywords"]:
            assert isinstance(kw, str)

    def test_keywords_nonempty_for_valid_text(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        data = response.json()
        assert len(data["keywords"]) > 0

    def test_short_text_returns_400(self, client):
        response = client.post("/api/analyze", json={"text": "短"})
        assert response.status_code == 400

    def test_empty_text_returns_400(self, client):
        response = client.post("/api/analyze", json={"text": ""})
        assert response.status_code == 400

    def test_missing_text_field_returns_422(self, client):
        response = client.post("/api/analyze", json={})
        assert response.status_code == 422

    def test_ai_text_keywords(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        data = response.json()
        expected_any = {"人工智能", "智能", "机器人", "语言识别", "图像识别"}
        found = set(data["keywords"]) & expected_any
        assert len(found) > 0, f"未找到预期关键词，实际: {data['keywords'][:10]}"

    def test_news_text_keywords(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_NEWS})
        data = response.json()
        assert len(data["keywords"]) > 0

    def test_tech_blog_keywords(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_TECH_BLOG})
        data = response.json()
        assert len(data["keywords"]) > 0

    def test_long_text_more_keywords(self, client):
        resp_medium = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        resp_long = client.post("/api/analyze", json={"text": SAMPLE_TEXT_LONG})
        assert len(resp_long.json()["keywords"]) >= len(resp_medium.json()["keywords"])

    def test_content_type_json(self, client):
        response = client.post("/api/analyze", json={"text": SAMPLE_TEXT_MEDIUM})
        assert "application/json" in response.headers["content-type"]

    def test_non_json_body_returns_422(self, client):
        response = client.post(
            "/api/analyze",
            content="not json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422
