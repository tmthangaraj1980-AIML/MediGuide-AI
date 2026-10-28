from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    article_id: str = Field(min_length=1)
    question: str = Field(min_length=1, max_length=500)


class ChatResponse(BaseModel):
    answer: str
    article_id: str
    source_section_id: str | None = None
    source_title: str | None = None
    source_url: str | None = None
    provider: str | None = None
    elapsed_ms: int | None = None
    matched: bool
