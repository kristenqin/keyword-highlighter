from fastapi import APIRouter, HTTPException

from app.schemas import AnalyzeRequest, AnalyzeResponse
from app.core.keyword_extractor import KeywordExtractor

router = APIRouter()
extractor = KeywordExtractor()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest):
    if not request.text or len(request.text.strip()) < 10:
        raise HTTPException(status_code=400, detail="文本长度不足（至少 10 字符）")

    keywords = extractor.extract(request.text)
    return AnalyzeResponse(keywords=[kw["text"] for kw in keywords])
