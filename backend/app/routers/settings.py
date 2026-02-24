"""Settings router — manage AI prompt templates and app configuration."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.prompt_template import PromptTemplate
from app.schemas.prompt_template import PromptTemplateResponse, PromptTemplateUpdate
from app.auth.dependencies import get_current_user

router = APIRouter()


# Default prompt templates — seeded on first access
DEFAULT_PROMPTS = [
    {
        "key": "pitch_system",
        "label": "Pitch — System Prompt",
        "description": "Instructs the AI how to write outreach emails. Controls tone, length, and style.",
        "content": """You are an expert B2B sales development representative.
Your job is to write short, personalized cold-outreach emails that:
- Feel human and conversational (NOT salesy)
- Reference something specific about the lead or their company
- Clearly state the value proposition
- End with a low-friction CTA (15-min call)
Keep the email under 150 words. Do NOT include a subject line — only the body.""",
    },
    {
        "key": "pitch_user",
        "label": "Pitch — User Prompt Template",
        "description": "Template with {placeholders} filled from lead/campaign data. Available: {name}, {company}, {role}, {location}, {website}, {target_industry}, {target_role}, {pitch_template}.",
        "content": """Write a personalized outreach email for this lead:

Lead info:
- Name: {name}
- Company: {company}
- Role: {role}
- Location: {location}
- Website: {website}

Campaign context:
- Target industry: {target_industry}
- Target role: {target_role}
- Pitch guidance: {pitch_template}

Write the email now:""",
    },
    {
        "key": "classify_system",
        "label": "Reply Classification — System Prompt",
        "description": "Instructs the AI how to classify email replies into categories.",
        "content": """You are an AI sales assistant that classifies email replies.
Classify the reply into EXACTLY one of these categories:
- interested: The person shows clear interest or wants to learn more
- maybe: The person is unsure, asks for more info, or is tentative
- no: The person declines, is not interested, or asks to be removed
- question: The person asks a specific question about the product/service

Respond in this exact JSON format:
{"classification": "<category>", "confidence": <0.0-1.0>, "suggested_action": "<brief action>"}""",
    },
]


async def _ensure_defaults(db: AsyncSession) -> None:
    """Seed default prompts if they don't exist."""
    result = await db.execute(select(PromptTemplate))
    existing_keys = {pt.key for pt in result.scalars().all()}

    for default in DEFAULT_PROMPTS:
        if default["key"] not in existing_keys:
            db.add(PromptTemplate(**default))

    await db.flush()


@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def list_prompts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all configurable AI prompt templates."""
    await _ensure_defaults(db)
    result = await db.execute(select(PromptTemplate).order_by(PromptTemplate.key))
    return result.scalars().all()


@router.get("/prompts/{key}", response_model=PromptTemplateResponse)
async def get_prompt(
    key: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific prompt template by key."""
    await _ensure_defaults(db)
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.key == key))
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    return prompt


@router.put("/prompts/{key}", response_model=PromptTemplateResponse)
async def update_prompt(
    key: str,
    data: PromptTemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a prompt template's content."""
    await _ensure_defaults(db)
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.key == key))
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")

    prompt.content = data.content
    await db.flush()
    await db.refresh(prompt)
    return prompt


@router.post("/prompts/{key}/reset", response_model=PromptTemplateResponse)
async def reset_prompt(
    key: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Reset a prompt template to its default content."""
    default = next((d for d in DEFAULT_PROMPTS if d["key"] == key), None)
    if not default:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No default for this key")

    result = await db.execute(select(PromptTemplate).where(PromptTemplate.key == key))
    prompt = result.scalar_one_or_none()
    if not prompt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")

    prompt.content = default["content"]
    await db.flush()
    await db.refresh(prompt)
    return prompt
