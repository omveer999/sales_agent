from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_leads: int
    total_campaigns: int
    total_messages_sent: int
    total_replies: int
    interested_count: int
    conversion_rate: float


class LeadsByStatus(BaseModel):
    status: str
    count: int


class CampaignPerformance(BaseModel):
    campaign_name: str
    sent: int
    replied: int
    interested: int
    reply_rate: float
