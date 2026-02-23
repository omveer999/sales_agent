"""Google Search scraper — finds potential leads from Google search results."""

import re
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.services.scraper.base import BaseScraper, LeadQuery, LeadResult


class GoogleScraper(BaseScraper):
    """Scrapes Google search results for potential B2B leads.

    Uses httpx for async HTTP requests and BeautifulSoup for parsing.
    Searches for company sites with contact info matching the given criteria.
    """

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    def _build_query(self, query: LeadQuery) -> str:
        """Build a Google search query string from the lead query."""
        parts = []
        if query.role:
            parts.append(f'"{query.role}"')
        if query.industry:
            parts.append(f'"{query.industry}"')
        if query.location:
            parts.append(query.location)
        parts.append("contact email site:linkedin.com/in OR site:crunchbase.com")
        return " ".join(parts)

    async def search(self, query: LeadQuery) -> list[LeadResult]:
        search_query = self._build_query(query)
        results: list[LeadResult] = []

        try:
            async with httpx.AsyncClient(headers=self.HEADERS, timeout=15.0) as client:
                response = await client.get(
                    "https://www.google.com/search",
                    params={"q": search_query, "num": min(query.max_results, 20)},
                )
                response.raise_for_status()

            soup = BeautifulSoup(response.text, "lxml")

            # Parse search result snippets
            for g in soup.select("div.g"):
                if len(results) >= query.max_results:
                    break

                title_el = g.select_one("h3")
                snippet_el = g.select_one("div[data-sncf]") or g.select_one(".VwiC3b")
                link_el = g.select_one("a[href]")

                if not title_el:
                    continue

                title = title_el.get_text(strip=True)
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                link = link_el["href"] if link_el else ""

                lead = self._extract_lead(title, snippet, link, query)
                if lead:
                    results.append(lead)

        except Exception as e:
            print(f"Google scraper error: {e}")

        return results

    def _extract_lead(
        self,
        title: str,
        snippet: str,
        link: str,
        query: LeadQuery,
    ) -> Optional[LeadResult]:
        """Attempt to extract lead info from a search result."""
        # Try to extract name from title (e.g. "John Doe - CTO - Company | LinkedIn")
        name = title.split(" - ")[0].split(" | ")[0].strip()
        if not name or len(name) < 2:
            return None

        # Determine if this is a LinkedIn profile
        linkedin_url = link if "linkedin.com/in" in link else None

        # Try to extract company from title
        company = None
        parts = title.split(" - ")
        if len(parts) >= 3:
            company = parts[2].split("|")[0].strip()
        elif len(parts) >= 2:
            company = parts[1].split("|")[0].strip()

        # Try to find email in snippet
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", snippet)
        email = email_match.group(0) if email_match else None

        # Extract role
        role = query.role or (parts[1].strip() if len(parts) >= 2 else None)

        website = link if "linkedin.com" not in link else None

        return LeadResult(
            name=name,
            email=email,
            company=company,
            role=role,
            location=query.location,
            linkedin_url=linkedin_url,
            website=website,
            metadata={"source_title": title, "snippet": snippet[:200]},
        )
