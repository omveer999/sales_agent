from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class PromptTemplateResponse(BaseModel):
    id: str
    key: str
    label: str
    description: Optional[str]
    content: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class PromptTemplateUpdate(BaseModel):
    content: str
