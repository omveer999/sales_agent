"""CSV / mock data importer — implements BaseScraper for local data."""

import csv
import io
from typing import Optional
from app.services.scraper.base import BaseScraper, LeadQuery, LeadResult


# Built-in mock data for instant demos
MOCK_LEADS = [
    LeadResult(name="Rahul Sharma", email="rahul@abctech.com", company="ABC Tech", role="CTO", location="Bangalore", website="https://abctech.com"),
    LeadResult(name="Priya Patel", email="priya@cloudnine.io", company="CloudNine", role="VP Engineering", location="Mumbai", website="https://cloudnine.io"),
    LeadResult(name="Alex Johnson", email="alex@startuphub.com", company="StartupHub", role="CEO", location="San Francisco", website="https://startuphub.com"),
    LeadResult(name="Sarah Chen", email="sarah@dataflow.ai", company="DataFlow AI", role="CTO", location="New York", website="https://dataflow.ai"),
    LeadResult(name="Vikram Singh", email="vikram@scalemind.in", company="ScaleMind", role="Engineering Manager", location="Delhi", website="https://scalemind.in"),
    LeadResult(name="Emily Davis", email="emily@saasbuilder.co", company="SaaSBuilder", role="Head of Product", location="London", website="https://saasbuilder.co"),
    LeadResult(name="Amit Kumar", email="amit@techforge.dev", company="TechForge", role="CTO", location="Pune", website="https://techforge.dev"),
    LeadResult(name="Lisa Wang", email="lisa@nextgen.io", company="NextGen Solutions", role="CEO", location="Austin", website="https://nextgen.io"),
    LeadResult(name="Rajesh Gupta", email="rajesh@infracloud.co", company="InfraCloud", role="VP Engineering", location="Hyderabad", website="https://infracloud.co"),
    LeadResult(name="Michael Brown", email="michael@devops360.com", company="DevOps360", role="Director of Engineering", location="Seattle", website="https://devops360.com"),
]


class CSVImporter(BaseScraper):
    """Import leads from CSV text or return mock data."""

    def __init__(self, csv_text: Optional[str] = None):
        self.csv_text = csv_text

    async def search(self, query: LeadQuery) -> list[LeadResult]:
        if self.csv_text:
            return self._parse_csv(query)
        return MOCK_LEADS[: query.max_results]

    def _parse_csv(self, query: LeadQuery) -> list[LeadResult]:
        reader = csv.DictReader(io.StringIO(self.csv_text))
        results = []
        for row in reader:
            if len(results) >= query.max_results:
                break
            results.append(
                LeadResult(
                    name=row.get("name", "Unknown"),
                    email=row.get("email"),
                    company=row.get("company"),
                    role=row.get("role"),
                    location=row.get("location"),
                    linkedin_url=row.get("linkedin_url"),
                    website=row.get("website"),
                )
            )
        return results
