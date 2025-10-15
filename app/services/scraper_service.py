from sqlalchemy.orm import Session
from datetime import datetime
import time
import logging
from typing import Optional
from app.models.inventory import Supplier
from app.models.scraper import ScraperRun
from app.scrapers import get_scraper

logger = logging.getLogger(__name__)

class ScraperService:
    """Service to run scrapers and track execution"""
    
    @staticmethod
    async def run_scraper_for_supplier(db: Session, supplier_id: int) -> ScraperRun:
        """Run scraper for a specific supplier"""
        # Get supplier
        supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise ValueError(f"Supplier {supplier_id} not found")
        
        # Create scraper run record
        scraper_run = ScraperRun(
            supplier_id=supplier_id,
            status="running",
            products_scraped=0,
            products_updated=0,
            products_added=0
        )
        db.add(scraper_run)
        db.commit()
        db.refresh(scraper_run)
        
        start_time = time.time()
        
        try:
            # Get scraper class
            scraper_class = get_scraper(supplier.name)
            if not scraper_class:
                raise ValueError(f"No scraper found for supplier: {supplier.name}")
            
            # Initialize scraper
            scraper = scraper_class(db, supplier_id)
            
            # Run scraper
            logger.info(f"Starting scraper for {supplier.name}")
            products = await scraper.scrape_all_categories()
            
            # Save products to database
            await scraper.save_products(products)
            
            # Update scraper run
            execution_time = time.time() - start_time
            scraper_run.status = "success" if not scraper.errors else "partial"
            scraper_run.products_scraped = scraper.products_scraped
            scraper_run.products_updated = scraper.products_updated
            scraper_run.products_added = scraper.products_added
            scraper_run.execution_time = execution_time
            scraper_run.completed_at = datetime.utcnow()
            scraper_run.error_message = "\n".join(scraper.errors) if scraper.errors else None
            
            # Update supplier last_scraped_at
            supplier.last_scraped_at = datetime.utcnow()
            
            db.commit()
            db.refresh(scraper_run)
            
            logger.info(f"Scraper completed for {supplier.name}: "
                       f"{scraper_run.products_scraped} products, "
                       f"{scraper_run.products_added} added, "
                       f"{scraper_run.products_updated} updated")
            
        except Exception as e:
            execution_time = time.time() - start_time
            scraper_run.status = "failed"
            scraper_run.error_message = str(e)
            scraper_run.execution_time = execution_time
            scraper_run.completed_at = datetime.utcnow()
            db.commit()
            logger.error(f"Scraper failed for {supplier.name}: {str(e)}")
            raise
        
        return scraper_run
