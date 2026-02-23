"""Abstract base class for all lead scrapers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LeadQuery:
    industry: Optional[str] = None
    location: Optional[str] = None
    role: Optional[str] = None
    company_size: Optional[str] = None
    max_results: int = 20


@dataclass
class LeadResult:
    name: str
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    website: Optional[str] = None
    metadata: dict = field(default_factory=dict)


class BaseScraper(ABC):
    """All lead scrapers must implement this interface."""

    @abstractmethod
    async def search(self, query: LeadQuery) -> list[LeadResult]:
        """Search for leads matching the given query."""
        ...
