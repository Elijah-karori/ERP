from celery import shared_task
import asyncio
from app.core.database import SessionLocal
from app.models.inventory import Supplier
from app.services.scraper_service import ScraperService
from app.scrapers import get_scraper
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def scrape_supplier_task(self, supplier_id: int):
    """Celery task to scrape a single supplier"""
    db = SessionLocal()
    try:
        logger.info(f"Starting scraper task for supplier {supplier_id}")
        
        # Run async scraper in sync context
        loop = asyncio.get_event_loop()
        scraper_run = loop.run_until_complete(
            ScraperService.run_scraper_for_supplier(db, supplier_id)
        )
        
        return {
            "supplier_id": supplier_id,
            "status": scraper_run.status,
            "products_scraped": scraper_run.products_scraped,
            "products_added": scraper_run.products_added,
            "products_updated": scraper_run.products_updated
        }
    
    except Exception as e:
        logger.error(f"Scraper task failed for supplier {supplier_id}: {str(e)}")
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
    finally:
        db.close()

@shared_task
def scrape_all_suppliers_task():
    """Celery task to scrape all active suppliers"""
    db = SessionLocal()
    try:
        suppliers = db.query(Supplier).filter(Supplier.is_active == True).all()
        
        results = []
        for supplier in suppliers:
            # Check if scraper exists
            if get_scraper(supplier.name):
                logger.info(f"Queuing scraper for {supplier.name}")
                # Queue individual scraper tasks
                scrape_supplier_task.delay(supplier.id)
                results.append({
                    "supplier_id": supplier.id,
                    "supplier_name": supplier.name,
                    "status": "queued"
                })
        
        return {"total_queued": len(results), "results": results}
    
    except Exception as e:
        logger.error(f"Error queueing scraper tasks: {str(e)}")
        raise
    finally:
        db.close()