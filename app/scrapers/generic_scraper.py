# scrapers/generic.py

from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from .base import BaseScraper
import logging

logger = logging.getLogger(__name__)


class GenericScraper(BaseScraper):
    def __init__(self, db: Session, supplier_id: int, supplier_name: Optional[str] = None, url: Optional[str] = None):
        """
        A generic scraper that extracts everything it can from any supplier website.

        Args:
            db (Session): SQLAlchemy database session
            supplier_id (int): ID of the supplier in DB
            supplier_name (Optional[str]): Human-readable supplier name (fallback is Generic Supplier {id})
            url (Optional[str]): Starting URL to scrape
        """
        super().__init__(db, supplier_id)
        self.supplier_name = supplier_name or f"Generic Supplier {supplier_id}"
        self.start_url = url

    def get_category_urls(self) -> List[Tuple[str, str]]:
        """
        Required abstract method.
        For the generic scraper, we only use the single start_url.
        """
        if not self.start_url:
            raise ValueError("GenericScraper requires a start_url to scrape")
        return [(self.start_url, "Generic")]

    async def scrape_generic(self, url: str):
        """
        Scrape any supplier page in a generic way:
          - Loads the page fully
          - Scrolls for lazy-loaded content
          - Extracts div/li/tr-based product blocks
          - Saves results to DB
        """
        logger.info(f"[GenericScraper] Starting scrape for supplier={self.supplier_name}, url={url}")

        # Load and scroll
        page = await self.load_page(url, wait_time=5000)
        if not page:
            logger.error("[GenericScraper] Failed to load page")
            return []

        # Try extracting product-like blocks
        product_cards = await self.extract_product_cards(page)
        if not product_cards:
            logger.warning("[GenericScraper] No product cards detected, attempting fallback")
            # Fallback: grab all <li> or <tr> items that look like products
            product_cards = await page.query_selector_all("li, tr")

        # Parse the cards into product dicts
        products = await self.extract_product_info(product_cards)
        if not products:
            logger.warning("[GenericScraper] No valid products extracted")
            return []

        # Save to DB
        saved = self.save_products(products)
        logger.info(f"[GenericScraper] Completed scrape, saved {len(saved)} products")

        return saved
