"""
AI Engine — unified LLM abstraction supporting OpenAI and Anthropic Claude.

Provides:
  - Pitch generation from lead + campaign context
  - Reply classification (interested / maybe / no / question)
"""

from typing import Optional
from app.config import settings
from app.schemas.message import ReplyClassifyResponse

# ---- Prompt templates --------------------------------------------------------

PITCH_SYSTEM_PROMPT = """You are an expert B2B sales development representative.
Your job is to write short, personalized cold-outreach emails that:
- Feel human and conversational (NOT salesy)
- Reference something specific about the lead or their company
- Clearly state the value proposition
- End with a low-friction CTA (15-min call)
Keep the email under 150 words. Do NOT include a subject line — only the body."""

PITCH_USER_TEMPLATE = """Write a personalized outreach email for this lead:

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

Write the email now:"""

CLASSIFY_SYSTEM_PROMPT = """You are an AI sales assistant that classifies email replies.
Classify the reply into EXACTLY one of these categories:
- interested: The person shows clear interest or wants to learn more
- maybe: The person is unsure, asks for more info, or is tentative
- no: The person declines, is not interested, or asks to be removed
- question: The person asks a specific question about the product/service

Respond in this exact JSON format:
{"classification": "<category>", "confidence": <0.0-1.0>, "suggested_action": "<brief action>"}"""

# ---- Provider implementations -----------------------------------------------


async def _openai_chat(system: str, user: str, model: str = "gpt-4o-mini") -> str:
    """Call OpenAI chat completions."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.7,
        max_tokens=500,
    )
    return response.choices[0].message.content.strip()


async def _claude_chat(system: str, user: str, model: str = "claude-sonnet-4-20250514") -> str:
    """Call Anthropic Claude messages API."""
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = await client.messages.create(
        model=model,
        max_tokens=500,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return response.content[0].text.strip()


# ---- Main engine class -------------------------------------------------------


class AIEngine:
    """Unified AI interface — provider selectable per call."""

    async def _chat(self, system: str, user: str, provider: str = "openai") -> str:
        if provider == "claude":
            if not settings.ANTHROPIC_API_KEY:
                raise ValueError("ANTHROPIC_API_KEY not configured")
            return await _claude_chat(system, user)
        else:
            if not settings.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY not configured")
            return await _openai_chat(system, user)

    async def generate_pitch(
        self,
        lead_context: dict,
        campaign_context: Optional[dict] = None,
        provider: str = "openai",
    ) -> str:
        campaign_context = campaign_context or {}
        user_prompt = PITCH_USER_TEMPLATE.format(
            name=lead_context.get("name", "there"),
            company=lead_context.get("company", "your company"),
            role=lead_context.get("role", ""),
            location=lead_context.get("location", ""),
            website=lead_context.get("website", ""),
            target_industry=campaign_context.get("target_industry", ""),
            target_role=campaign_context.get("target_role", ""),
            pitch_template=campaign_context.get("pitch_template", ""),
        )
        return await self._chat(PITCH_SYSTEM_PROMPT, user_prompt, provider)

    async def classify_reply(
        self,
        reply_text: str,
        provider: str = "openai",
    ) -> ReplyClassifyResponse:
        import json

        raw = await self._chat(
            CLASSIFY_SYSTEM_PROMPT,
            f"Classify this reply:\n\n{reply_text}",
            provider,
        )

        try:
            data = json.loads(raw)
            return ReplyClassifyResponse(
                classification=data["classification"],
                confidence=data["confidence"],
                suggested_action=data["suggested_action"],
            )
        except (json.JSONDecodeError, KeyError):
            # Fallback if LLM doesn't return valid JSON
            return ReplyClassifyResponse(
                classification="question",
                confidence=0.5,
                suggested_action="Review manually",
            )
