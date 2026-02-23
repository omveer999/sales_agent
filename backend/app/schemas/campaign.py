from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class CampaignCreate(BaseModel):
    name: str
    target_industry: Optional[str] = None
    target_role: Optional[str] = None
    target_location: Optional[str] = None
    pitch_template: Optional[str] = None


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    target_industry: Optional[str] = None
    target_role: Optional[str] = None
    target_location: Optional[str] = None
    pitch_template: Optional[str] = None
    status: Optional[str] = None


class CampaignResponse(BaseModel):
    id: str
    user_id: str
    name: str
    target_industry: Optional[str]
    target_role: Optional[str]
    target_location: Optional[str]
    pitch_template: Optional[str]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CampaignWithStats(CampaignResponse):
    total_messages: int = 0
    sent_count: int = 0
    replied_count: int = 0
    interested_count: int = 0


class PitchGenerateRequest(BaseModel):
    lead_id: str
    campaign_id: str
    provider: str = "openai"  # openai or claude


class PitchGenerateResponse(BaseModel):
    pitch: str
    provider: str
