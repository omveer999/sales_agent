"""Lead Finder service — orchestrates multiple scraper backends."""

from app.schemas.lead import LeadSearchQuery
from app.services.scraper.base import LeadQuery, LeadResult
from app.services.scraper.csv_import import CSVImporter
from app.services.scraper.google import GoogleScraper
from app.services.scraper.linkedin import LinkedInScraper


class LeadFinderService:
    """Orchestrates lead discovery across multiple sources."""

    def __init__(self):
        self._scrapers = {
            "google": GoogleScraper(),
            "linkedin": LinkedInScraper(),
            "mock": CSVImporter(),
            "csv": CSVImporter(),
        }

    async def search(self, query: LeadSearchQuery) -> list[LeadResult]:
        """Search for leads using the specified source."""
        scraper = self._scrapers.get(query.source)
        if not scraper:
            raise ValueError(f"Unknown source: {query.source}. Use: {list(self._scrapers.keys())}")

        lead_query = LeadQuery(
            industry=query.industry,
            location=query.location,
            role=query.role,
            company_size=query.company_size,
            max_results=query.max_results,
        )

        return await scraper.search(lead_query)

    async def search_all(self, query: LeadSearchQuery) -> list[LeadResult]:
        """Search across all sources and deduplicate by email."""
        all_leads: list[LeadResult] = []
        seen_emails: set[str] = set()

        for source_name, scraper in self._scrapers.items():
            if source_name == "mock":
                continue

            lead_query = LeadQuery(
                industry=query.industry,
                location=query.location,
                role=query.role,
                company_size=query.company_size,
                max_results=query.max_results,
            )

            try:
                results = await scraper.search(lead_query)
                for lead in results:
                    if lead.email and lead.email in seen_emails:
                        continue
                    if lead.email:
                        seen_emails.add(lead.email)
                    all_leads.append(lead)
            except Exception as e:
                print(f"Error searching {source_name}: {e}")

        return all_leads[: query.max_results]
