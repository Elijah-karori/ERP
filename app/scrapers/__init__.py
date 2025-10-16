# app/scrapers/__init__.py
from app.scrapers.base import BaseScraper
from app.scrapers.cptechmall import CPTechMallScraper
from app.scrapers.nile_computers import NileComputersScraper
from app.scrapers.ctc_solutions import CTCSolutionsScraper
from app.scrapers.generic_scraper import GenericScraper

SCRAPER_REGISTRY = {
    "cptechmall": CPTechMallScraper,
    "nile_computers": NileComputersScraper,
    "ctc_solutions": CTCSolutionsScraper,
}

def get_scraper(supplier_name: str, **kwargs):
    """Get scraper class (or instance) by supplier name"""
    scraper_key = supplier_name.lower().replace(" ", "_").replace("-", "_")
    
    # ✅ Handle generic scraper separately (requires url & db)
    if scraper_key == "generic":
        return GenericScraper(**kwargs)

    # Direct match
    if scraper_key in SCRAPER_REGISTRY:
        return SCRAPER_REGISTRY[scraper_key](**kwargs)
    
    # Partial match
    for key, scraper in SCRAPER_REGISTRY.items():
        if key in scraper_key or scraper_key in key:
            return scraper(**kwargs)
    
    return None
