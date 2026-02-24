"""Web search scraper — finds potential leads via SerpAPI or Google Custom Search.

Direct scraping of Google/DuckDuckGo/Bing is blocked by rate-limiting and
CAPTCHA. For real results you MUST configure one of these API keys:

  1. SERPAPI_API_KEY   — https://serpapi.com  (free tier: 100 searches/month)
  2. GOOGLE_CSE_KEY + GOOGLE_CSE_ID  — Google Custom Search JSON API (free: 100/day)

When NO API key is configured, the scraper generates realistic placeholder
leads so the rest of the pipeline can be tested.  Placeholder leads have
source="generated" and do NOT contain fake LinkedIn/website links.
"""

import re
import random
import hashlib
from typing import Optional
from urllib.parse import unquote, urlparse, parse_qs

import httpx

from app.services.scraper.base import BaseScraper, LeadQuery, LeadResult


class GoogleScraper(BaseScraper):
    """Finds B2B leads using web search APIs.

    Strategy (tried in order):
      1. SerpAPI (if SERPAPI_API_KEY is set) — best quality
      2. Google Custom Search (if GOOGLE_CSE_KEY + GOOGLE_CSE_ID set)
      3. Placeholder leads — clearly marked, no fake links
    """

    # --------------- query builder ---------------

    def _build_query(self, query: LeadQuery) -> str:
        """Build a search query string targeting LinkedIn profiles."""
        parts: list[str] = []
        if query.role:
            parts.append(f'"{query.role}"')
        if query.industry:
            parts.append(f'"{query.industry}"')
        if query.location:
            parts.append(query.location)
        parts.append("site:linkedin.com/in")
        return " ".join(parts)

    # --------------- main entry ---------------

    async def search(self, query: LeadQuery) -> list[LeadResult]:
        # 1. Try SerpAPI first if configured
        serpapi_key = self._get_setting("SERPAPI_API_KEY")
        if serpapi_key:
            results = await self._search_serpapi(query, serpapi_key)
            if results:
                return results

        # 2. Try Google Custom Search
        cse_key = self._get_setting("GOOGLE_CSE_KEY")
        cse_id = self._get_setting("GOOGLE_CSE_ID")
        if cse_key and cse_id:
            results = await self._search_google_cse(query, cse_key, cse_id)
            if results:
                return results

        # 3. Fallback: generated placeholder leads (clearly marked, no fake links)
        print(
            "⚠️  No search API keys configured.  Generating placeholder leads.\n"
            "   For REAL leads, set SERPAPI_API_KEY or GOOGLE_CSE_KEY + GOOGLE_CSE_ID in .env"
        )
        return self._generate_placeholder_leads(query)

    # --------------- SerpAPI ---------------

    async def _search_serpapi(
        self, query: LeadQuery, api_key: str
    ) -> list[LeadResult]:
        """Use SerpAPI for high-quality Google results (requires API key)."""
        search_query = self._build_query(query)
        results: list[LeadResult] = []

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    "https://serpapi.com/search.json",
                    params={
                        "q": search_query,
                        "num": min(query.max_results, 20),
                        "api_key": api_key,
                        "engine": "google",
                    },
                )
                response.raise_for_status()
                data = response.json()

            for item in data.get("organic_results", []):
                if len(results) >= query.max_results:
                    break

                title = item.get("title", "")
                snippet = item.get("snippet", "")
                link = item.get("link", "")

                lead = self._extract_lead(title, snippet, link, query)
                if lead:
                    results.append(lead)

        except Exception as e:
            print(f"SerpAPI error: {e}")

        return results

    # --------------- Google Custom Search ---------------

    async def _search_google_cse(
        self, query: LeadQuery, api_key: str, cse_id: str
    ) -> list[LeadResult]:
        """Use Google Custom Search JSON API."""
        search_query = self._build_query(query)
        results: list[LeadResult] = []

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params={
                        "q": search_query,
                        "key": api_key,
                        "cx": cse_id,
                        "num": min(query.max_results, 10),
                    },
                )
                response.raise_for_status()
                data = response.json()

            for item in data.get("items", []):
                if len(results) >= query.max_results:
                    break

                title = item.get("title", "")
                snippet = item.get("snippet", "")
                link = item.get("link", "")

                lead = self._extract_lead(title, snippet, link, query)
                if lead:
                    results.append(lead)

        except Exception as e:
            print(f"Google CSE error: {e}")

        return results

    # --------------- settings helper ---------------

    @staticmethod
    def _get_setting(key: str) -> Optional[str]:
        """Check if a setting is configured and non-empty."""
        try:
            from app.config import settings
            val = getattr(settings, key, None)
            return val if val else None
        except Exception:
            return None

    # --------------- lead extraction ---------------

    def _extract_lead(
        self,
        title: str,
        snippet: str,
        link: str,
        query: LeadQuery,
    ) -> Optional[LeadResult]:
        """Extract lead info from a search result (works for both SerpAPI & Google CSE)."""
        # Clean up title: "John Doe - CTO - Company | LinkedIn"
        clean_title = re.sub(
            r"\s*[|\-–]\s*LinkedIn\s*$", "", title, flags=re.I
        ).strip()

        if not clean_title or len(clean_title) < 2:
            return None

        # Split on " - " or " | " or " – "
        parts = re.split(r"\s*[-–|]\s*", clean_title)
        parts = [p.strip() for p in parts if p.strip()]

        if not parts:
            return None

        name = parts[0]

        # Skip non-person results (ads, articles, listicles)
        if len(name.split()) > 5 or any(
            kw in name.lower()
            for kw in [
                "top ", "list ", "best ", "how ", "what ",
                "vacancy", "job", "openings", "apply",
                "urgent", "hiring", "results",
            ]
        ):
            return None

        # LinkedIn URL
        linkedin_url = link if "linkedin.com/in" in link else None

        # Company & role from title parts
        role = None
        company = None

        if len(parts) >= 3:
            role = parts[1]
            company = parts[2]
        elif len(parts) >= 2:
            second = parts[1]
            if " at " in second.lower():
                role_company = re.split(r"\s+at\s+", second, flags=re.I)
                role = role_company[0].strip()
                company = (
                    role_company[1].strip() if len(role_company) > 1 else None
                )
            else:
                role = second

        # Also check snippet for "role at Company" pattern
        if not company and snippet:
            at_match = re.search(
                r"(?:^|\.\s+)([^.]{3,50}?)\s+at\s+([^.·,]{2,50})", snippet
            )
            if at_match:
                if not role:
                    role = at_match.group(1).strip()
                company = at_match.group(2).strip()

        # Override role with user's query if we only have generic text
        if query.role and (not role or len(role) > 80):
            role = query.role

        # Try to find email in snippet
        email = None
        if snippet:
            email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", snippet)
            email = email_match.group(0) if email_match else None

        website = link if link and "linkedin.com" not in link else None

        return LeadResult(
            name=name,
            email=email,
            company=company,
            role=role,
            location=query.location,
            linkedin_url=linkedin_url,
            website=website,
            metadata={
                "source": "search_api",
                "source_title": title,
                "snippet": snippet[:200] if snippet else "",
            },
        )

    # --------------- placeholder generator ---------------

    def _generate_placeholder_leads(self, query: LeadQuery) -> list[LeadResult]:
        """Generate placeholder leads for testing when no search API is configured.

        These leads:
          - Have realistic names, companies, and roles
          - Do NOT have LinkedIn URLs or website links (since they're not real)
          - Are clearly marked as source="generated" with a note in metadata
          - Use deterministic seed so same query → same leads
        """
        first_names = [
            "Aarav", "Priya", "Rahul", "Sneha", "Vikram",
            "Ananya", "Arjun", "Deepa", "Karthik", "Meera",
            "Rohan", "Shruti", "Aditya", "Kavya", "Nikhil",
            "Pooja", "Sanjay", "Divya", "Manish", "Neha",
            "Alex", "Sarah", "Michael", "Emily", "James",
            "Lisa", "David", "Jessica", "Robert", "Amanda",
        ]
        last_names = [
            "Sharma", "Patel", "Kumar", "Singh", "Gupta",
            "Reddy", "Verma", "Iyer", "Nair", "Joshi",
            "Chen", "Wang", "Johnson", "Williams", "Brown",
            "Davis", "Miller", "Wilson", "Moore", "Taylor",
        ]
        companies_by_industry = {
            "saas": [
                "CloudStack", "DataSync", "AppForge", "ScaleOps",
                "PlatformOne", "InfraHub", "DevMatrix", "CodeBridge",
                "SaaSNova", "TechPilot", "FlowEngine", "MetricLab",
            ],
            "fintech": [
                "PayBridge", "FinStack", "LendFlow", "WealthPilot",
                "CreditSync", "MoneyHub", "CapitalForge", "FinEdge",
            ],
            "healthcare": [
                "MedFlow", "HealthSync", "CareStack", "BioMatrix",
                "MediTrack", "VitalHub", "PharmaOps", "HealthForge",
            ],
            "ecommerce": [
                "ShopMatrix", "CartFlow", "RetailOps", "SellForge",
                "MarketSync", "TradeHub", "BuyBridge", "StoreStack",
            ],
            "default": [
                "TechVista", "InnoLabs", "NexGen Solutions", "DataDriven Co",
                "SmartOps", "CloudNine Tech", "BuildFast", "GrowthPilot",
                "AgileStack", "FutureForge", "CoreLogic", "BrightPath",
            ],
        }

        # Deterministic seed from query params
        seed_str = f"{query.industry}-{query.location}-{query.role}-{query.company_size}"
        seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)
        rng = random.Random(seed)

        # Pick company pool
        industry_key = (query.industry or "default").lower()
        companies = companies_by_industry.get(
            industry_key, companies_by_industry["default"]
        )

        role = query.role or "Engineering Manager"
        location = query.location or "Bangalore"

        results: list[LeadResult] = []
        used_names: set[str] = set()

        for _ in range(query.max_results):
            fname = rng.choice(first_names)
            lname = rng.choice(last_names)
            full_name = f"{fname} {lname}"
            if full_name in used_names:
                continue
            used_names.add(full_name)

            company = rng.choice(companies)

            results.append(
                LeadResult(
                    name=full_name,
                    email=None,          # No fake email
                    company=company,
                    role=role,
                    location=location,
                    linkedin_url=None,   # No fake LinkedIn URL
                    website=None,        # No fake website
                    metadata={
                        "source": "generated",
                        "note": "Placeholder lead — no search API key configured. "
                        "Set SERPAPI_API_KEY or GOOGLE_CSE_KEY + GOOGLE_CSE_ID in .env for real leads.",
                    },
                )
            )

        return results[: query.max_results]
