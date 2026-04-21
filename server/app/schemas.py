from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    text: str


class AnalyzeResponse(BaseModel):
    keywords: list[str]


class ParagraphInput(BaseModel):
    id: str
    text: str


class ParagraphResult(BaseModel):
    id: str
    keywords: list[str]


class AnalyzeParagraphsRequest(BaseModel):
    paragraphs: list[ParagraphInput]


class AnalyzeParagraphsResponse(BaseModel):
    paragraphs: list[ParagraphResult]
