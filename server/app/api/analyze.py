from fastapi import APIRouter
from app.schemas import AnalyzeRequest, AnalyzeResponse

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest):
    """
    分析文本并提取关键词

    此为占位符实现，后续将集成分词、候选生成和评分逻辑
    """
    # TODO: 实现分词、关键词提取和评分逻辑
    # 1. 调用 tokenizer 进行分词
    # 2. 调用 candidate 生成候选关键词
    # 3. 调用 scoring 进行评分排序

    # 暂时返回空列表
    return AnalyzeResponse(keywords=[])
