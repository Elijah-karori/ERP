from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime
import logging
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup, Tag
from playwright.sync_api import sync_playwright
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.models.inventory import Product, Supplier
from app.models.scraper import ProductPriceHistory, ScraperRun as ScraperRunModel

logger = logging.getLogger(__name__)


class ScrapedProduct:
    """Data class for scraped product"""
    def __init__(
        self,
        name: str,
        price: float,
        sku: Optional[str] = None,
        stock_status: Optional[str] = None,
        image_url: Optional[str] = None,
        product_url: Optional[str] = None,
        specifications: Optional[Dict] = None,
        category: Optional[str] = None
    ):
        self.name = name.strip() if name else "Unnamed Product"
        self.price = price if price and price > 0 else 0.0
        self.sku = sku
        self.stock_status = stock_status or "in_stock"
        self.image_url = image_url
        self.product_url = product_url
        self.specifications = specifications or {}
        self.category = category or "Uncategorized"


class BaseScraper(ABC):
    """Synchronous Playwright scraper base class"""

    WAIT_BEFORE_SCROLL_MS = 5000
    EXTRA_WAIT_MS = 5000
    SCROLL_STEPS = 4
    SCROLL_STEP_MS = 1000
    MAX_PAGES = 10

    COMMON_CARD_SELECTORS = [
        "div.product", "div.product-item", "article.product", ".product-card",
        ".product-box-2", ".product-list-item", ".grid-item",
        ".product-thumb", ".card.product", ".aiz-card-box", ".product-block",
        "li.product", ".product-wrapper", "[data-product-id]"
    ]

    PRICE_RE = re.compile(
        r'(?:KSh|KES|USD|US\$|€|EUR|CHF|AUD|GBP|¥|\$|£)\s?[\d\.,]+|[\d\.,]+\s?(?:KSh|KES|USD|EUR|GBP|£|\$)',
        re.I
    )

    def __init__(self, db: Session, supplier_id: int):
        self.db = db
        self.supplier_id = supplier_id
        self.products_scraped = 0
        self.products_added = 0
        self.products_updated = 0
        self.errors = []
        self.seen_urls = set()
        self.seen_names = set()

    @abstractmethod
    def get_category_urls(self) -> List[tuple]:
        """Return list of (url, category) pairs"""
        pass

    def find_price(self, text: str) -> Optional[str]:
        """Extract price from text - finds largest number as price"""
        if not text:
            return None
        
        # Find all numbers in the text
        all_numbers = re.findall(r'[\d,]+(?:\.[\d]{1,2})?', text)
        if all_numbers:
            # Convert to floats and find the largest (likely the price, not quantity)
            numbers_cleaned = []
            for num in all_numbers:
                try:
                    clean = num.replace(',', '')
                    val = float(clean) if '.' in clean else int(clean)
                    if val >= 10:  # Ignore numbers < 10 (likely quantity)
                        numbers_cleaned.append((val, num))
                except:
                    continue
            
            if numbers_cleaned:
                # Return the largest number
                largest = max(numbers_cleaned, key=lambda x: x[0])
                return largest[1]
        
        return None

    def clean_price(self, price_text: str) -> Optional[float]:
        """Clean and parse price"""
        if not price_text:
            return None
        price_text = re.sub(r'[^\d.,]', '', price_text)
        price_text = price_text.replace(',', '')
        try:
            return float(price_text)
        except:
            return None

    def img_src(self, img_tag, base_url: str = "") -> Optional[str]:
        """Extract image source from various attributes"""
        if not img_tag:
            return None
        for attr in ("data-src", "data-original", "data-lazy-src", "src", "data-srcset", "srcset"):
            v = img_tag.get(attr)
            if v:
                if attr in ("srcset", "data-srcset"):
                    candidates = v.split(',')
                    return urljoin(base_url, candidates[-1].strip().split()[0])
                return urljoin(base_url, v)
        return None

    def bfs_find_wrappers(self, soup: BeautifulSoup, min_children=4, min_img_children=2):
        """BFS detection of product wrapper containers"""
        wrappers = []
        for node in soup.find_all(True):
            children = node.find_all(recursive=False)
            if len(children) < min_children:
                continue
            img_children = sum(1 for c in children if c.find('img'))
            if img_children >= min_img_children:
                wrappers.append((node, len(children), img_children))
        wrappers.sort(key=lambda x: (x[1], x[2]), reverse=True)
        return [w for w, _, _ in wrappers]

    def extract_candidate_fields(self, card: Tag, base_url: str, category: str) -> Optional[ScrapedProduct]:
        """Extract product fields with validation and cleaning"""
        try:
            # Title extraction
            title = None
            
            for h in card.find_all(['h1', 'h2', 'h3', 'h4', 'h5'], limit=3):
                text = h.get_text(" ", strip=True)
                if text and len(text) > 3:
                    title = text
                    break
            
            if not title:
                a = card.find('a', attrs={'title': True})
                if a and a.get('title'):
                    title = a['title'].strip()
            
            if not title:
                a = card.find('a', href=True)
                if a:
                    text = a.get_text(" ", strip=True)
                    if text and len(text) > 3:
                        title = text
            
            if not title:
                img = card.find('img')
                if img and img.get('alt'):
                    title = img['alt'].strip()

            # Price extraction
            card_text = card.get_text(" ", strip=True)
            price_str = self.find_price(card_text)
            price = self.clean_price(price_str) if price_str else 0.0

            # Clean title: Remove price prefix and metadata
            if title and price and price > 0:
                # Remove "1 KSh 5,999" type prefix
                title = re.sub(r'^\d+\s*(?:KSh|KES|USD|\$)\s*[\d,]+\s*', '', title, flags=re.I)
                # Remove location info
                title = re.sub(r',?\s*Nairobi[^,]*$', '', title, flags=re.I)
                # Remove condition tags
                title = re.sub(r'\s*(Brand New|Used|Bulk prices)$', '', title, flags=re.I)
                # Clean extra spaces
                title = re.sub(r'\s+', ' ', title).strip()

            # Image
            img_tag = card.find('img')
            img = self.img_src(img_tag, base_url) if img_tag else None

            # Product URL
            link = None
            a = card.find('a', href=True)
            if a:
                href = a['href']
                if not re.search(r'(login|register|cart|checkout|account|contact)', href.lower()):
                    link = urljoin(base_url, href)

            # Validation
            if not title or len(title) < 3:
                return None
            
            if not price and not img:
                return None
            
            if price and price < 10:  # Skip suspiciously low prices
                return None
            
            # Deduplication
            if link and link in self.seen_urls:
                return None
            
            title_normalized = title.lower().strip()
            if title_normalized in self.seen_names:
                return None
            
            if link:
                self.seen_urls.add(link)
            self.seen_names.add(title_normalized)

            logger.debug(f"✓ {title[:40]} - KSh {price}")
            
            return ScrapedProduct(
                name=title,
                price=price,
                category=category,
                image_url=img,
                product_url=link,
                stock_status="in_stock"
            )

        except Exception as e:
            logger.warning(f"Error extracting: {str(e)}")
            return None

    def scrape_category(self, url: str, category: str) -> List[ScrapedProduct]:
        """Scrape all pages for a category"""
        all_products = []
        page_count = 0
        current_url = url

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
            page = browser.new_page()
            page.set_viewport_size({"width": 1920, "height": 1080})

            while page_count < self.MAX_PAGES:
                page_count += 1
                logger.info(f"📄 Page {page_count}: {current_url}")
                
                try:
                    page.goto(current_url, timeout=60000, wait_until="networkidle")
                except:
                    try:
                        page.goto(current_url, timeout=60000, wait_until="domcontentloaded")
                    except:
                        break

                # Wait and scroll
                page.wait_for_timeout(self.WAIT_BEFORE_SCROLL_MS)
                page.wait_for_timeout(self.EXTRA_WAIT_MS)
                
                for _ in range(self.SCROLL_STEPS):
                    page.mouse.wheel(0, 3000)
                    page.wait_for_timeout(self.SCROLL_STEP_MS)
                
                for _ in range(self.SCROLL_STEPS):
                    page.mouse.wheel(0, -3000)
                    page.wait_for_timeout(self.SCROLL_STEP_MS // 2)
                
                page.wait_for_timeout(2000)

                html = page.content()
                soup = BeautifulSoup(html, "lxml")

                # Find product cards
                cards = []
                for sel in self.COMMON_CARD_SELECTORS:
                    found = soup.select(sel)
                    if found and len(found) > 1:
                        cards = found
                        logger.info(f"✓ {sel} → {len(cards)} cards")
                        break
                
                if not cards:
                    wrappers = self.bfs_find_wrappers(soup)
                    if wrappers:
                        wrapper = wrappers[0]
                        children = [c for c in wrapper.find_all(recursive=False) if isinstance(c, Tag)]
                        cards = [c for c in children if c.find('img') or c.find('a')]
                        logger.info(f"✓ BFS → {len(cards)} cards")

                if not cards:
                    logger.error(f"❌ No products found")
                    break

                # Extract products
                page_products = []
                for card in cards:
                    product = self.extract_candidate_fields(card, current_url, category)
                    if product:
                        page_products.append(product)
                
                logger.info(f"   ✓ Extracted {len(page_products)} products")
                all_products.extend(page_products)

                # Pagination
                next_href = None
                a = soup.select_one('a[rel="next"]')
                if a and a.get('href'):
                    next_href = a['href']
                
                if not next_href:
                    a = soup.find('a', string=re.compile(r'\bnext\b|»', re.I))
                    if a and a.get('href'):
                        next_href = a['href']

                if next_href:
                    next_url = urljoin(current_url, next_href)
                    if next_url != current_url:
                        current_url = next_url
                        continue
                
                break

            browser.close()

        logger.info(f"✅ Total: {len(all_products)} products")
        return all_products

    def save_products(self, products: List[ScrapedProduct], scraper_run: Optional[ScraperRunModel] = None):
        """Save products to database"""
        if not products:
            logger.warning("No products to save")
            return {"added": 0, "updated": 0}
        
        supplier = self.db.query(Supplier).filter(Supplier.id == self.supplier_id).first()
        if not supplier:
            logger.error(f"❌ Supplier {self.supplier_id} not found")
            return {"added": 0, "updated": 0}
        
        added, updated = 0, 0

        for p in products:
            try:
                sku = p.sku or f"AUTO-{abs(hash(p.name)) % 1000000}"
                
                existing = self.db.query(Product).filter(
                    Product.supplier_id == self.supplier_id,
                    Product.name == p.name
                ).first()

                if not existing:
                    new_product = Product(
                        supplier_id=self.supplier_id,
                        name=p.name,
                        sku=sku,
                        unit_price=p.price,
                        category=p.category,
                        image_url=p.image_url,
                        supplier_product_url=p.product_url,
                        stock_status=p.stock_status,
                        quantity_in_stock=0,
                        reorder_level=10,
                        is_active=True,
                        last_scraped_at=datetime.utcnow()
                    )
                    self.db.add(new_product)
                    self.db.flush()
                    added += 1
                    
                else:
                    if existing.unit_price != p.price and existing.unit_price > 0:
                        price_change = p.price - existing.unit_price
                        price_change_pct = (price_change / existing.unit_price) * 100
                        
                        history = ProductPriceHistory(
                            product_id=existing.id,
                            old_price=existing.unit_price,
                            new_price=p.price,
                            price_change=price_change,
                            price_change_percent=price_change_pct
                        )
                        self.db.add(history)
                        existing.unit_price = p.price
                        updated += 1
                    
                    existing.last_scraped_at = datetime.utcnow()

                self.db.commit()

            except SQLAlchemyError as e:
                self.db.rollback()
                logger.error(f"❌ DB error: {str(e)}")
                continue

        if scraper_run:
            scraper_run.products_scraped = len(products)
            scraper_run.products_added = added
            scraper_run.products_updated = updated
            self.db.commit()

        logger.info(f"✅ Saved: {added} added, {updated} updated")
        self.products_added = added
        self.products_updated = updated
        self.products_scraped = len(products)
        
        return {"added": added, "updated": updated}