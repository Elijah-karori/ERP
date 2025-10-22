# =====================================================================
# FILE: app/api/v1/procurement.py
# =====================================================================
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.procurement import PurchaseOrderCreate, PurchaseOrderRead
from app.services.procurement_service import ProcurementService
from app.schemas.procurement import PurchaseCreate, PurchaseResponse


router = APIRouter()

@router.post("/orders", response_model=PurchaseOrderRead, status_code=status.HTTP_201_CREATED)
def create_purchase_order(data: PurchaseOrderCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProcurementService.create_purchase_order(db, data.supplier_id, data.items, current_user.id)

@router.post("/orders/{purchase_id}/approve", response_model=PurchaseOrderRead)
def approve_purchase_order(purchase_id: int, approved: bool, notes: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProcurementService.approve_purchase_with_workflow(db, purchase_id, current_user, approved, notes)

@router.get("/orders/pending", response_model=List[PurchaseOrderRead])
def list_pending_orders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProcurementService.get_pending_purchases(db)


@router.post("/", response_model=PurchaseResponse)
def create_purchase(data: PurchaseCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProcurementService.create_purchase(db, data.supplier_id, current_user.id, data.items, data.notes)

@router.post("/{purchase_id}/approve")
def approve_purchase(purchase_id: int, approve: bool, comment: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return ProcurementService.approve_purchase_with_workflow(db, purchase_id, current_user.id, approve, comment)

@router.post("/{purchase_id}/mark-ordered")
def mark_ordered(purchase_id: int, db: Session = Depends(get_db)):
    return ProcurementService.mark_purchase_ordered(db, purchase_id)