from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class LeadCreate(BaseModel):
    name: str
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    location: Optional[str] = None
    source: str = "manual"
    linkedin_url: Optional[str] = None
    website: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    linkedin_url: Optional[str] = None
    website: Optional[str] = None


class LeadResponse(BaseModel):
    id: str
    user_id: str
    name: str
    email: Optional[str]
    company: Optional[str]
    role: Optional[str]
    location: Optional[str]
    source: str
    status: str
    linkedin_url: Optional[str]
    website: Optional[str]
    metadata_json: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


class LeadSearchQuery(BaseModel):
    industry: Optional[str] = None
    location: Optional[str] = None
    role: Optional[str] = None
    company_size: Optional[str] = None
    source: str = "google"  # google, linkedin, csv
    max_results: int = 20


class LeadListResponse(BaseModel):
    leads: list[LeadResponse]
    total: int
    page: int
    per_page: int
