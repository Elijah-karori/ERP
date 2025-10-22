# =====================================================================
# FILE: app/services/procurement_service.py
# =====================================================================
from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
import logging

from app.models.procurement import Purchase, PurchaseItem, ProcurementStatus
from app.models.inventory import Supplier, Product
from app.models.user import User
from app.services.workflow_service import WorkflowService

logger = logging.getLogger(__name__)


class ProcurementService:
    """Handles procurement lifecycle, including workflow approvals"""

    # --------------------------------------------------------------
    # CREATE PURCHASE ORDER
    # --------------------------------------------------------------
    @staticmethod
    def create_purchase_order(db: Session, supplier_id: int, items: List[dict], requester_id: int) -> Purchase:
        supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise ValueError("Supplier not found")

        purchase = Purchase(
            supplier_id=supplier_id,
            requester_id=requester_id,
            purchase_number=f"PO-{int(datetime.utcnow().timestamp())}",
            status=ProcurementStatus.SUBMITTED,
            request_date=datetime.utcnow(),
        )
        db.add(purchase)
        db.flush()

        total = Decimal('0.00')
        for item in items:
            product = db.query(Product).filter(Product.id == item["product_id"]).first()
            if not product:
                raise ValueError(f"Product {item['product_id']} not found")

            unit_price = Decimal(str(item.get("unit_price", product.unit_price)))
            total_price = unit_price * Decimal(str(item["quantity"]))
            db.add(PurchaseItem(
                purchase_id=purchase.id,
                product_id=product.id,
                quantity=item["quantity"],
                unit_price=unit_price,
                total_price=total_price,
            ))
            total += total_price

        purchase.total_amount = total
        
        try:
            WorkflowService.start_workflow_instance(
                db=db,
                data={
                    "workflow_id": 1,  # or dynamically resolve by model
                    "related_model": "purchase",
                    "related_id": purchase.id,
                    "initiated_by": requester_id,
                },
            )
        except Exception as e:
            logger.warning(f"Could not start workflow for purchase {purchase.id}: {e}")
        db.commit()
        db.refresh(purchase)
        logger.info(f"✓ Created purchase order {purchase.purchase_number}")
        return purchase

    # --------------------------------------------------------------
    # APPROVE WITH WORKFLOW
    # --------------------------------------------------------------
    @staticmethod
    def approve_purchase_with_workflow(db: Session, purchase_id: int, approver: User, approved: bool, notes: Optional[str] = None):
        purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
        if not purchase:
            raise ValueError("Purchase not found")

        purchase.status = ProcurementStatus.APPROVED if approved else ProcurementStatus.REJECTED
        purchase.updated_at = datetime.utcnow()

        # Advance workflow
        try:
            WorkflowService.advance_stage(
                db=db,
                related_model="purchase",
                related_id=purchase.id,
                actor_id=approver.id,
                action="approve" if approved else "reject",
            )
        except Exception as e:
            logger.warning(f"Workflow not found or failed for Purchase {purchase.id}: {e}")

        db.commit()
        db.refresh(purchase)
        return purchase

    # --------------------------------------------------------------
    # GET PENDING PURCHASES
    # --------------------------------------------------------------
    @staticmethod
    def get_pending_purchases(db: Session, limit: int = 50):
        return (
            db.query(Purchase)
            .filter(Purchase.status == ProcurementStatus.SUBMITTED)
            .order_by(Purchase.created_at.desc())
            .limit(limit)
            .all()
        )

    # --------------------------------------------------------------
    # MARK ORDERED
    # --------------------------------------------------------------
    @staticmethod
    def mark_purchase_ordered(db: Session, purchase_id: int):
        purchase = db.query(Purchase).filter(Purchase.id == purchase_id).first()
        if not purchase:
            raise ValueError("Purchase not found")

        if purchase.status != ProcurementStatus.APPROVED:
            raise ValueError("Purchase must be approved before marking as ordered")

        purchase.status = ProcurementStatus.ORDERED
        purchase.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(purchase)
        return purchase
