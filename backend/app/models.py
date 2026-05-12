from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)


class DriveFile(BaseModel):
    id: str
    name: str
    mime_type: str
    web_view_link: str | None = None
    modified_time: str | None = None
    created_time: str | None = None
    size: str | None = None
    owners: list[str] = Field(default_factory=list)


class SearchPlan(BaseModel):
    q: str
    explanation: str
    page_size: int = Field(default=10, ge=1, le=25)


class ChatResponse(BaseModel):
    answer: str
    query: str
    results: list[DriveFile]

