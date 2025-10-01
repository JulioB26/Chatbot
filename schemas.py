# godin_app/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Literal, List

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: List[ChatMessage] = Field(default_factory=list)
    system: Optional[str] = None
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_output_tokens: int = Field(300, ge=1, le=4000)

class ChatResponse(BaseModel):
    reply: str
    model: str
    usage_input_tokens: int | None = None
    usage_output_tokens: int | None = None
