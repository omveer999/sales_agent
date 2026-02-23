from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.campaign import Campaign
from app.models.message import Message
from app.schemas.campaign import (
    CampaignCreate, CampaignUpdate, CampaignResponse,
    CampaignWithStats, PitchGenerateRequest, PitchGenerateResponse,
)
from app.auth.dependencies import get_current_user

router = APIRouter()


@router.get("", response_model=list[CampaignWithStats])
async def list_campaigns(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Campaign).where(Campaign.user_id == current_user.id)
    if status_filter:
        query = query.where(Campaign.status == status_filter)
    query = query.order_by(Campaign.created_at.desc())

    result = await db.execute(query)
    campaigns = result.scalars().all()

    campaigns_with_stats = []
    for campaign in campaigns:
        # Get message stats
        msg_query = select(func.count(Message.id)).where(Message.campaign_id == campaign.id)
        total_result = await db.execute(msg_query)
        total_messages = total_result.scalar() or 0

        replied_query = select(func.count(Message.id)).where(
            Message.campaign_id == campaign.id,
            Message.reply.isnot(None),
        )
        replied_result = await db.execute(replied_query)
        replied_count = replied_result.scalar() or 0

        interested_query = select(func.count(Message.id)).where(
            Message.campaign_id == campaign.id,
            Message.reply_status == "interested",
        )
        interested_result = await db.execute(interested_query)
        interested_count = interested_result.scalar() or 0

        campaigns_with_stats.append(
            CampaignWithStats(
                **CampaignResponse.model_validate(campaign).model_dump(),
                total_messages=total_messages,
                sent_count=total_messages,
                replied_count=replied_count,
                interested_count=interested_count,
            )
        )

    return campaigns_with_stats


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    data: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    campaign = Campaign(user_id=current_user.id, **data.model_dump())
    db.add(campaign)
    await db.flush()
    await db.refresh(campaign)
    return campaign


@router.get("/{campaign_id}", response_model=CampaignWithStats)
async def get_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    # Get stats
    msg_count = await db.execute(
        select(func.count(Message.id)).where(Message.campaign_id == campaign.id)
    )
    total_messages = msg_count.scalar() or 0

    replied_count_q = await db.execute(
        select(func.count(Message.id)).where(
            Message.campaign_id == campaign.id, Message.reply.isnot(None)
        )
    )
    replied_count = replied_count_q.scalar() or 0

    interested_count_q = await db.execute(
        select(func.count(Message.id)).where(
            Message.campaign_id == campaign.id, Message.reply_status == "interested"
        )
    )
    interested_count = interested_count_q.scalar() or 0

    return CampaignWithStats(
        **CampaignResponse.model_validate(campaign).model_dump(),
        total_messages=total_messages,
        sent_count=total_messages,
        replied_count=replied_count,
        interested_count=interested_count,
    )


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    data: CampaignUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(campaign, key, value)

    await db.flush()
    await db.refresh(campaign)
    return campaign


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    await db.delete(campaign)


@router.post("/generate-pitch", response_model=PitchGenerateResponse)
async def generate_pitch(
    data: PitchGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.lead import Lead

    # Get lead
    lead_result = await db.execute(
        select(Lead).where(Lead.id == data.lead_id, Lead.user_id == current_user.id)
    )
    lead = lead_result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    # Get campaign
    campaign_result = await db.execute(
        select(Campaign).where(Campaign.id == data.campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = campaign_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    from app.services.ai_engine import AIEngine

    ai = AIEngine()
    lead_context = {
        "name": lead.name,
        "company": lead.company,
        "role": lead.role,
        "location": lead.location,
        "website": lead.website,
        "linkedin_url": lead.linkedin_url,
    }
    campaign_context = {
        "target_industry": campaign.target_industry,
        "target_role": campaign.target_role,
        "pitch_template": campaign.pitch_template,
    }

    pitch = await ai.generate_pitch(lead_context, campaign_context, provider=data.provider)
    return PitchGenerateResponse(pitch=pitch, provider=data.provider)
