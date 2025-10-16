import asyncio
from fastapi import APIRouter, Body, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import require_permissions
from app.models.user import User
from app.models.inventory import Supplier
from app.models.scraper import ScraperRun as ScraperRunModel, ProductPriceHistory
from app.schemas.scraper import ScraperRun, PriceHistory
from app.services.scraper_service import ScraperService

router = APIRouter()

@router.post("/suppliers/{supplier_id}/scrape", response_model=ScraperRun)
async def trigger_scraper(
    supplier_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["inventory:write", "procurement:write"]))
):
    """Manually trigger scraper for a supplier"""
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")

    from app.scrapers import get_scraper
    scraper_class = get_scraper(supplier.name)  # type: ignore
    if not scraper_class:
        raise HTTPException(status_code=400, detail=f"No scraper configured for supplier: {supplier.name}")

    try:
        # run sync scraper inside thread
        scraper_run = await asyncio.to_thread(ScraperService.run_scraper_for_supplier, db, supplier_id)
        return scraper_run
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraper failed: {str(e)}")


@router.post("/scrape-generic")
async def scrape_generic_url(
    url: str = Body(..., embed=True),
    category: str = Body("Generic", embed=True),
    supplier_id: int = Body(0, embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["inventory:write"]))
):
    """Scrape products from any arbitrary URL provided by frontend"""
    from app.scrapers import get_scraper
    try:
        # ✅ FIX: don't pass category here, only supplier_name + url
        scraper = get_scraper(
            "generic",
            db=db,
            supplier_id=supplier_id,
           # supplier_name="Generic Supplier",
            url=url
        )
        if not scraper:
            raise HTTPException(status_code=400, detail="Generic scraper not available")

        def run_scraper():
            all_products = []
            for u, cat in scraper.get_category_urls():
                # ✅ category is injected here when scraping
                products = scraper.scrape_category(u, category or cat)
                all_products.extend(products)
                scraper.save_products(products)
            return all_products

        all_products = await asyncio.to_thread(run_scraper)

        return {
            "status": "success",
            "count": len(all_products),
            "products": [
                {
                    "name": p.name,
                    "price": p.price,
                    "category": p.category,
                    "image_url": p.image_url,
                    "product_url": p.product_url,
                }
                for p in all_products
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generic scrape failed: {str(e)}")


@router.post("/scrape-all")
async def scrape_all_suppliers(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["inventory:write"]))
):
    """Trigger scrapers for all active suppliers"""
    suppliers = db.query(Supplier).filter(Supplier.is_active == True).all()

    results = []
    for supplier in suppliers:
        from app.scrapers import get_scraper
        if get_scraper(supplier.name):  # type: ignore
            try:
                scraper_run = await asyncio.to_thread(ScraperService.run_scraper_for_supplier, db, supplier.id) # pyright: ignore[reportArgumentType]
                results.append({
                    "supplier_id": supplier.id,
                    "supplier_name": supplier.name,
                    "status": scraper_run.status, # type: ignore
                    "products_scraped": scraper_run.products_scraped, # pyright: ignore[reportAttributeAccessIssue]
                })
            except Exception as e:
                results.append({
                    "supplier_id": supplier.id,
                    "supplier_name": supplier.name,
                    "status": "failed",
                    "error": str(e),
                })

    return {"results": results}

@router.get("/price-history/{product_id}", response_model=List[PriceHistory])
async def get_price_history(
    product_id: int,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["inventory:read"]))
):
    """Get price change history for a product"""
    history = db.query(ProductPriceHistory).filter(
        ProductPriceHistory.product_id == product_id
    ).order_by(ProductPriceHistory.recorded_at.desc()).limit(limit).all()
    
    return history

@router.get("/price-drops")
async def get_recent_price_drops(
    days: int = 7,
    min_drop_percent: float = 5.0,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["inventory:read", "procurement:read"]))
):
    """Get products with recent price drops"""
    from datetime import datetime, timedelta
    from sqlalchemy import and_
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    price_drops = db.query(ProductPriceHistory).filter(
        and_(
            ProductPriceHistory.recorded_at >= cutoff_date,
            ProductPriceHistory.price_change_percent <= -min_drop_percent
        )
    ).order_by(ProductPriceHistory.price_change_percent.asc()).limit(50).all()
    
    result = []
    for drop in price_drops:
        from app.models.inventory import Product
        product = db.query(Product).filter(Product.id == drop.product_id).first()
        if product:
            result.append({
                "product_id": product.id,
                "product_name": product.name,
                "old_price": float(drop.old_price), # pyright: ignore[reportArgumentType]
                "new_price": float(drop.new_price), # pyright: ignore[reportArgumentType]
                "price_drop": float(abs(drop.price_change)), # pyright: ignore[reportArgumentType]
                "price_drop_percent": float(abs(drop.price_change_percent)), # pyright: ignore[reportArgumentType]
                "recorded_at": drop.recorded_at,
                "supplier_id": product.supplier_id
            })
    
    return result
