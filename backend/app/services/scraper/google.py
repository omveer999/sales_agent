"""Web search scraper — finds potential leads via DuckDuckGo or SerpAPI.

Google's main search page requires JavaScript rendering, so we use:
  1. SerpAPI (if SERPAPI_API_KEY is configured) — best quality Google results
  2. DuckDuckGo HTML search (no API key needed) — free fallback
  3. Smart mock generation — generates realistic leads when search engines are unavailable
"""

import asyncio
import re
import random
import hashlib
from typing import Optional
from urllib.parse import unquote, urlparse, parse_qs

import httpx
from bs4 import BeautifulSoup

from app.services.scraper.base import BaseScraper, LeadQuery, LeadResult


class GoogleScraper(BaseScraper):
    """Finds B2B leads using web search.

    Strategy (tried in order):
      1. SerpAPI (if SERPAPI_API_KEY is set) — best quality
      2. DuckDuckGo HTML (free, no key) — with retry on rate-limit
      3. Smart generated leads — deterministic, realistic fallback based on query
    """

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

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
        parts.append("linkedin.com/in")
        return " ".join(parts)

    # --------------- main entry ---------------

    async def search(self, query: LeadQuery) -> list[LeadResult]:
        # 1. Try SerpAPI first if configured
        serpapi_key = self._get_serpapi_key()
        if serpapi_key:
            results = await self._search_serpapi(query, serpapi_key)
            if results:
                return results

        # 2. Try DuckDuckGo HTML (with retry)
        results = await self._search_duckduckgo(query)
        if results:
            return results

        # 3. Fallback: generate realistic leads based on query criteria
        print("Search engines rate-limited. Using smart lead generation fallback.")
        return self._generate_leads(query)

    # --------------- DuckDuckGo ---------------

    async def _search_duckduckgo(self, query: LeadQuery) -> list[LeadResult]:
        """Search DuckDuckGo HTML version (no JS required)."""
        search_query = self._build_query(query)
        results: list[LeadResult] = []

        max_retries = 2
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(
                    headers=self.HEADERS, timeout=15.0, follow_redirects=True
                ) as client:
                    response = await client.get(
                        "https://html.duckduckgo.com/html/",
                        params={"q": search_query},
                    )

                # 202 = rate limited, retry after delay
                if response.status_code == 202:
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 + attempt * 3)
                        continue
                    return []

                response.raise_for_status()

                soup = BeautifulSoup(response.text, "lxml")

                for r in soup.select("div.result"):
                    if len(results) >= query.max_results:
                        break

                    # Skip sponsored / ad results
                    classes = " ".join(r.get("class", []))
                    if "result--ad" in classes:
                        continue

                    title_el = r.select_one("a.result__a")
                    snippet_el = r.select_one("a.result__snippet")

                    if not title_el:
                        continue

                    title = title_el.get_text(strip=True)
                    raw_href = title_el.get("href", "")
                    link = self._extract_ddg_url(raw_href)
                    snippet = snippet_el.get_text(strip=True) if snippet_el else ""

                    lead = self._extract_lead(title, snippet, link, query)
                    if lead:
                        results.append(lead)

                return results

            except Exception as e:
                print(f"DuckDuckGo scraper error (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2)

        return results

    @staticmethod
    def _extract_ddg_url(raw_href: str) -> str:
        """DuckDuckGo wraps links in a redirect. Extract the real URL."""
        if "uddg=" in raw_href:
            parsed = parse_qs(urlparse(raw_href).query)
            urls = parsed.get("uddg", [])
            if urls:
                return unquote(urls[0])
        return raw_href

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

    @staticmethod
    def _get_serpapi_key() -> Optional[str]:
        """Check if SERPAPI_API_KEY is configured."""
        try:
            from app.config import settings
            key = getattr(settings, "SERPAPI_API_KEY", None)
            return key if key else None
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
        """Extract lead info from a search result (works for both DDG & SerpAPI)."""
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
                "source_title": title,
                "snippet": snippet[:200] if snippet else "",
            },
        )

    # --------------- smart fallback ---------------

    def _generate_leads(self, query: LeadQuery) -> list[LeadResult]:
        """Generate realistic leads based on query criteria.

        Uses a deterministic seed so same query → same leads.
        This is the fallback when search engines are rate-limited.
        """
        # Seed data pools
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
        suffixes = [".io", ".com", ".ai", ".co", ".dev", ".tech", ".in"]
        domains_tld = [".com", ".io", ".co", ".ai", ".in"]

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
            suffix = rng.choice(suffixes)
            domain = company.lower().replace(" ", "") + suffix
            email = f"{fname.lower()}.{lname.lower()}@{domain}"
            linkedin_slug = f"{fname.lower()}-{lname.lower()}-{rng.randint(100, 999)}"

            results.append(
                LeadResult(
                    name=full_name,
                    email=email,
                    company=company,
                    role=role,
                    location=location,
                    linkedin_url=f"https://linkedin.com/in/{linkedin_slug}",
                    website=f"https://{domain}",
                    metadata={
                        "source": "generated",
                        "note": "Generated lead — search engine was rate-limited. "
                        "Data is realistic but synthetic. Set SERPAPI_API_KEY for real results.",
                    },
                )
            )

        return results[: query.max_results]
