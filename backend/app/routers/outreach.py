from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.lead import Lead
from app.models.campaign import Campaign
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageResponse, ReplyClassifyRequest, ReplyClassifyResponse
from app.schemas.analytics import DashboardStats, LeadsByStatus, CampaignPerformance
from app.auth.dependencies import get_current_user

router = APIRouter()


@router.post("/send", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a single outreach message."""
    # Verify lead belongs to user
    lead_result = await db.execute(
        select(Lead).where(Lead.id == data.lead_id, Lead.user_id == current_user.id)
    )
    lead = lead_result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    # Verify campaign belongs to user
    campaign_result = await db.execute(
        select(Campaign).where(Campaign.id == data.campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = campaign_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    # Send email
    if data.channel == "email" and lead.email:
        from app.services.email_service import EmailService
        email_svc = EmailService()
        await email_svc.send_email(
            to_email=lead.email,
            subject=f"Quick question for {lead.name}",
            body=data.content,
        )

    # Save message
    message = Message(
        campaign_id=data.campaign_id,
        lead_id=data.lead_id,
        channel=data.channel,
        content=data.content,
    )
    db.add(message)

    # Update lead status
    if lead.status == "new":
        lead.status = "contacted"

    await db.flush()
    await db.refresh(message)
    return message


@router.post("/launch/{campaign_id}")
async def launch_campaign(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    lead_ids: Optional[list[str]] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Launch a campaign: generate pitches and send to all selected leads."""
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    campaign.status = "active"
    await db.flush()

    # Queue background task
    background_tasks.add_task(
        _execute_campaign,
        campaign_id=campaign_id,
        user_id=current_user.id,
        lead_ids=lead_ids,
    )

    return {"status": "launched", "campaign_id": str(campaign_id)}


async def _execute_campaign(
    campaign_id: str,
    user_id: str,
    lead_ids: Optional[list[str]] = None,
):
    """Background task to execute campaign outreach."""
    import asyncio
    import random
    from app.database import async_session
    from app.services.ai_engine import AIEngine
    from app.services.email_service import EmailService

    ai = AIEngine()
    email_svc = EmailService()

    async with async_session() as db:
        # Get campaign
        result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
        campaign = result.scalar_one_or_none()
        if not campaign:
            return

        # Get leads
        lead_query = select(Lead).where(Lead.user_id == user_id)
        if lead_ids:
            lead_query = lead_query.where(Lead.id.in_(lead_ids))
        else:
            lead_query = lead_query.where(Lead.status == "new")

        lead_result = await db.execute(lead_query)
        leads = lead_result.scalars().all()

        for lead in leads:
            try:
                # Generate personalized pitch
                lead_context = {
                    "name": lead.name,
                    "company": lead.company,
                    "role": lead.role,
                    "location": lead.location,
                    "website": lead.website,
                }
                campaign_context = {
                    "target_industry": campaign.target_industry,
                    "target_role": campaign.target_role,
                    "pitch_template": campaign.pitch_template,
                }

                pitch = await ai.generate_pitch(lead_context, campaign_context)

                # Send email if lead has email
                if lead.email:
                    await email_svc.send_email(
                        to_email=lead.email,
                        subject=f"Quick question for {lead.name}",
                        body=pitch,
                    )

                # Save message
                message = Message(
                    campaign_id=campaign_id,
                    lead_id=lead.id,
                    channel="email",
                    content=pitch,
                )
                db.add(message)
                lead.status = "contacted"

                await db.commit()

                # Random delay between sends (30-120 seconds)
                delay = random.randint(30, 120)
                await asyncio.sleep(delay)

            except Exception as e:
                print(f"Error sending to {lead.name}: {e}")
                continue

        # Mark campaign as completed
        campaign.status = "completed"
        await db.commit()


@router.post("/classify-reply", response_model=ReplyClassifyResponse)
async def classify_reply(
    data: ReplyClassifyRequest,
    current_user: User = Depends(get_current_user),
):
    """Classify a lead's reply using AI."""
    from app.services.ai_engine import AIEngine

    ai = AIEngine()
    result = await ai.classify_reply(data.reply_text, provider=data.provider)
    return result


@router.get("/messages/{campaign_id}", response_model=list[MessageResponse])
async def list_campaign_messages(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Verify campaign belongs to user
    campaign_result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == current_user.id)
    )
    if not campaign_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    result = await db.execute(
        select(Message)
        .where(Message.campaign_id == campaign_id)
        .order_by(Message.sent_at.desc())
    )
    return result.scalars().all()


# ===== Analytics / Dashboard Endpoints =====


@router.get("/dashboard/stats", response_model=DashboardStats)
async def dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Total leads
    lead_count = await db.execute(
        select(func.count(Lead.id)).where(Lead.user_id == current_user.id)
    )
    total_leads = lead_count.scalar() or 0

    # Total campaigns
    campaign_count = await db.execute(
        select(func.count(Campaign.id)).where(Campaign.user_id == current_user.id)
    )
    total_campaigns = campaign_count.scalar() or 0

    # Total messages sent (via campaigns owned by user)
    msg_count = await db.execute(
        select(func.count(Message.id))
        .join(Campaign, Message.campaign_id == Campaign.id)
        .where(Campaign.user_id == current_user.id)
    )
    total_messages_sent = msg_count.scalar() or 0

    # Total replies
    reply_count = await db.execute(
        select(func.count(Message.id))
        .join(Campaign, Message.campaign_id == Campaign.id)
        .where(Campaign.user_id == current_user.id, Message.reply.isnot(None))
    )
    total_replies = reply_count.scalar() or 0

    # Interested
    interested = await db.execute(
        select(func.count(Message.id))
        .join(Campaign, Message.campaign_id == Campaign.id)
        .where(Campaign.user_id == current_user.id, Message.reply_status == "interested")
    )
    interested_count = interested.scalar() or 0

    conversion_rate = (interested_count / total_messages_sent * 100) if total_messages_sent > 0 else 0.0

    return DashboardStats(
        total_leads=total_leads,
        total_campaigns=total_campaigns,
        total_messages_sent=total_messages_sent,
        total_replies=total_replies,
        interested_count=interested_count,
        conversion_rate=round(conversion_rate, 2),
    )


@router.get("/dashboard/leads-by-status", response_model=list[LeadsByStatus])
async def leads_by_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead.status, func.count(Lead.id))
        .where(Lead.user_id == current_user.id)
        .group_by(Lead.status)
    )
    return [LeadsByStatus(status=row[0], count=row[1]) for row in result.all()]


@router.get("/dashboard/campaign-performance", response_model=list[CampaignPerformance])
async def campaign_performance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    campaigns_result = await db.execute(
        select(Campaign).where(Campaign.user_id == current_user.id).order_by(Campaign.created_at.desc())
    )
    campaigns = campaigns_result.scalars().all()

    performance = []
    for campaign in campaigns:
        sent_q = await db.execute(
            select(func.count(Message.id)).where(Message.campaign_id == campaign.id)
        )
        sent = sent_q.scalar() or 0

        replied_q = await db.execute(
            select(func.count(Message.id)).where(
                Message.campaign_id == campaign.id, Message.reply.isnot(None)
            )
        )
        replied = replied_q.scalar() or 0

        interested_q = await db.execute(
            select(func.count(Message.id)).where(
                Message.campaign_id == campaign.id, Message.reply_status == "interested"
            )
        )
        interested = interested_q.scalar() or 0

        reply_rate = (replied / sent * 100) if sent > 0 else 0.0

        performance.append(
            CampaignPerformance(
                campaign_name=campaign.name,
                sent=sent,
                replied=replied,
                interested=interested,
                reply_rate=round(reply_rate, 2),
            )
        )

    return performance
