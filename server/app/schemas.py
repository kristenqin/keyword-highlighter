from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    """分析请求"""
    text: str


class AnalyzeResponse(BaseModel):
    """分析响应"""
    keywords: list[str]
