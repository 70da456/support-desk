from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class SourceOut(BaseModel):
    filename: str
    location: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    ticket_id: str | None = None


class DocumentOut(BaseModel):
    id: str
    filename: str
    chunks: int


class TicketOut(BaseModel):
    id: str
    order_id: str
    reason: str
    created_at: str


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
