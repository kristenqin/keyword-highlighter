from fastapi import APIRouter, HTTPException

from app.schemas import (
    AnalyzeRequest, AnalyzeResponse,
    AnalyzeParagraphsRequest, AnalyzeParagraphsResponse, ParagraphResult,
)
from app.core.keyword_extractor import KeywordExtractor

router = APIRouter()
extractor = KeywordExtractor()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest):
    if not request.text or len(request.text.strip()) < 10:
        raise HTTPException(status_code=400, detail="文本长度不足（至少 10 字符）")
    keywords = extractor.extract(request.text)
    return AnalyzeResponse(keywords=[kw["text"] for kw in keywords])


@router.post("/analyze/paragraphs", response_model=AnalyzeParagraphsResponse)
async def analyze_paragraphs(request: AnalyzeParagraphsRequest):
    if not request.paragraphs:
        raise HTTPException(status_code=400, detail="段落列表不能为空")

    results = extractor.extract_paragraphs(
        [{"id": p.id, "text": p.text} for p in request.paragraphs]
    )
    return AnalyzeParagraphsResponse(
        paragraphs=[ParagraphResult(id=r["id"], keywords=r["keywords"]) for r in results]
    )
