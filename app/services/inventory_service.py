# =====================================================================
# FILE: app/services/inventory_service.py
# =====================================================================
from sqlalchemy.orm import Session
from fastapi import HTTPException
from decimal import Decimal
from datetime import datetime
import logging

from app.models.inventory import Product, Supplier
from app.models.procurement import PurchaseItem
from app.models.user import User

logger = logging.getLogger(__name__)

class InventoryService:
    """Manages inventory stock, supplier updates, and restocking after approvals."""

    @staticmethod
    def update_stock_from_purchase(db: Session, purchase_id: int):
        """Increase stock levels after approved purchase"""
        from app.models.procurement import PurchaseOrder

        purchase = db.query(PurchaseOrder).filter(PurchaseOrder.id == purchase_id).first()
        if not purchase or purchase.status != "approved":
            raise HTTPException(status_code=400, detail="Purchase order not approved")

        items = db.query(PurchaseItem).filter(PurchaseItem.purchase_id == purchase_id).all()
        for item in items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if not product:
                continue
            product.quantity_in_stock += item.quantity
            product.updated_at = datetime.utcnow()
        db.commit()
        logger.info(f"✓ Stock updated from purchase #{purchase_id}")
        return True

    @staticmethod
    def get_low_stock_products(db: Session, threshold: int = 10):
        """Return products below threshold"""
        return db.query(Product).filter(Product.quantity_in_stock <= Product.reorder_level).limit(threshold).all()
