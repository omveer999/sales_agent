from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class MessageCreate(BaseModel):
    campaign_id: str
    lead_id: str
    channel: str = "email"
    content: str


class MessageResponse(BaseModel):
    id: str
    campaign_id: str
    lead_id: str
    channel: str
    content: str
    reply: Optional[str]
    reply_status: Optional[str]
    sent_at: datetime
    replied_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ReplyClassifyRequest(BaseModel):
    reply_text: str
    provider: str = "openai"


class ReplyClassifyResponse(BaseModel):
    classification: str  # interested, maybe, no, question
    confidence: float
    suggested_action: str
