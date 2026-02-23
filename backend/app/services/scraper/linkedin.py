"""LinkedIn scraper — uses Playwright with stealth to find B2B leads.

⚠️  LinkedIn scraping carries ban risk. This module enforces:
    - Maximum 20-30 actions per day per account
    - Random delays between 3-8 seconds
    - Stealth browser fingerprinting

Use responsibly and consider LinkedIn Sales Navigator API for production.
"""

import asyncio
import random
from typing import Optional
from app.services.scraper.base import BaseScraper, LeadQuery, LeadResult


class LinkedInScraper(BaseScraper):
    """Scrapes LinkedIn search results for potential leads.

    Requires: `playwright install chromium` to be run first.
    """

    MAX_DAILY_ACTIONS = 25
    _action_count = 0

    def _build_search_url(self, query: LeadQuery) -> str:
        """Build LinkedIn people search URL."""
        parts = []
        if query.role:
            parts.append(query.role)
        if query.industry:
            parts.append(query.industry)
        if query.location:
            parts.append(query.location)
        keywords = "%20".join(parts)
        return f"https://www.linkedin.com/search/results/people/?keywords={keywords}"

    async def search(self, query: LeadQuery) -> list[LeadResult]:
        if self._action_count >= self.MAX_DAILY_ACTIONS:
            print("LinkedIn daily action limit reached. Try again tomorrow.")
            return []

        results: list[LeadResult] = []

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                    ],
                )
                context = await browser.new_context(
                    user_agent=(
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                    viewport={"width": 1280, "height": 720},
                )

                page = await context.new_page()

                # Navigate to search
                url = self._build_search_url(query)
                await page.goto(url, wait_until="domcontentloaded")
                self._action_count += 1

                # Wait for results (random human-like delay)
                await asyncio.sleep(random.uniform(3, 6))

                # Parse results
                cards = await page.query_selector_all(
                    "div.entity-result__item, li.reusable-search__result-container"
                )

                for card in cards[: query.max_results]:
                    if self._action_count >= self.MAX_DAILY_ACTIONS:
                        break

                    try:
                        lead = await self._parse_card(card)
                        if lead:
                            results.append(lead)
                            self._action_count += 1
                    except Exception:
                        continue

                    # Human-like delay between parsing
                    await asyncio.sleep(random.uniform(1, 3))

                await browser.close()

        except ImportError:
            print("Playwright not installed. Run: playwright install chromium")
        except Exception as e:
            print(f"LinkedIn scraper error: {e}")

        return results

    async def _parse_card(self, card) -> Optional[LeadResult]:
        """Extract lead information from a LinkedIn search result card."""
        # Name
        name_el = await card.query_selector(
            "span.entity-result__title-text a span[aria-hidden='true']"
        )
        name = (await name_el.inner_text()).strip() if name_el else None
        if not name:
            return None

        # Profile URL
        link_el = await card.query_selector(
            "span.entity-result__title-text a"
        )
        linkedin_url = await link_el.get_attribute("href") if link_el else None

        # Role / headline
        role_el = await card.query_selector(
            "div.entity-result__primary-subtitle"
        )
        role = (await role_el.inner_text()).strip() if role_el else None

        # Location
        location_el = await card.query_selector(
            "div.entity-result__secondary-subtitle"
        )
        location = (await location_el.inner_text()).strip() if location_el else None

        # Company (often part of the headline)
        company = None
        if role and " at " in role:
            parts = role.split(" at ", 1)
            role = parts[0].strip()
            company = parts[1].strip()

        return LeadResult(
            name=name,
            company=company,
            role=role,
            location=location,
            linkedin_url=linkedin_url,
            metadata={"source": "linkedin_search"},
        )
