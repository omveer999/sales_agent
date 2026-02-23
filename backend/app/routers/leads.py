import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate, LeadResponse, LeadSearchQuery, LeadListResponse
from app.auth.dependencies import get_current_user

router = APIRouter()


@router.get("", response_model=LeadListResponse)
async def list_leads(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    source_filter: Optional[str] = Query(None, alias="source"),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Lead).where(Lead.user_id == current_user.id)
    count_query = select(func.count(Lead.id)).where(Lead.user_id == current_user.id)

    if status_filter:
        query = query.where(Lead.status == status_filter)
        count_query = count_query.where(Lead.status == status_filter)

    if source_filter:
        query = query.where(Lead.source == source_filter)
        count_query = count_query.where(Lead.source == source_filter)

    if search:
        search_term = f"%{search}%"
        query = query.where(
            (Lead.name.ilike(search_term))
            | (Lead.company.ilike(search_term))
            | (Lead.email.ilike(search_term))
        )
        count_query = count_query.where(
            (Lead.name.ilike(search_term))
            | (Lead.company.ilike(search_term))
            | (Lead.email.ilike(search_term))
        )

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(Lead.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    leads = result.scalars().all()

    return LeadListResponse(leads=leads, total=total, page=page, per_page=per_page)


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    data: LeadCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    lead = Lead(user_id=current_user.id, **data.model_dump())
    db.add(lead)
    await db.flush()
    await db.refresh(lead)
    return lead


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead).where(Lead.id == lead_id, Lead.user_id == current_user.id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    return lead


@router.patch("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: str,
    data: LeadUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead).where(Lead.id == lead_id, Lead.user_id == current_user.id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(lead, key, value)

    await db.flush()
    await db.refresh(lead)
    return lead


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Lead).where(Lead.id == lead_id, Lead.user_id == current_user.id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    await db.delete(lead)


@router.post("/import/csv", response_model=list[LeadResponse])
async def import_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV",
        )

    content = await file.read()
    text = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))

    leads = []
    for row in reader:
        lead = Lead(
            user_id=current_user.id,
            name=row.get("name", "Unknown"),
            email=row.get("email"),
            company=row.get("company"),
            role=row.get("role"),
            location=row.get("location"),
            source="csv",
            linkedin_url=row.get("linkedin_url"),
            website=row.get("website"),
        )
        db.add(lead)
        leads.append(lead)

    await db.flush()
    for lead in leads:
        await db.refresh(lead)

    return leads


@router.post("/search", response_model=list[LeadResponse])
async def search_leads_external(
    query: LeadSearchQuery,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search for leads using external sources (Google, LinkedIn)."""
    from app.services.lead_finder import LeadFinderService

    finder = LeadFinderService()
    found_leads = await finder.search(query)

    # Save found leads to database
    saved_leads = []
    for lead_data in found_leads:
        lead = Lead(
            user_id=current_user.id,
            name=lead_data.name,
            email=lead_data.email,
            company=lead_data.company,
            role=lead_data.role,
            location=lead_data.location,
            source=query.source,
            linkedin_url=lead_data.linkedin_url,
            website=lead_data.website,
            metadata_json=lead_data.metadata,
        )
        db.add(lead)
        saved_leads.append(lead)

    await db.flush()
    for lead in saved_leads:
        await db.refresh(lead)

    return saved_leads
