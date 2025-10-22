# =====================================================================
# FILE: app/schemas/procurement.py
# =====================================================================
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from decimal import Decimal


# ---------------------------------------------------------------------
# ITEM SCHEMAS
# ---------------------------------------------------------------------
class PurchaseItemBase(BaseModel):
    product_id: int
    quantity: int
    unit_price: Decimal = Field(..., description="Unit price for the product")
    total_price: Optional[Decimal] = None


class PurchaseItemCreate(PurchaseItemBase):
    pass


class PurchaseItemRead(PurchaseItemBase):
    id: int

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------
# PURCHASE ORDER SCHEMAS
# ---------------------------------------------------------------------
class PurchaseOrderBase(BaseModel):
    supplier_id: int
    notes: Optional[str] = None


class PurchaseOrderCreate(PurchaseOrderBase):
    items: List[PurchaseItemCreate]


class PurchaseOrderRead(PurchaseOrderBase):
    id: int
    purchase_number: str
    total_amount: Decimal
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    items: List[PurchaseItemRead] = []

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------
# PURCHASE APPROVAL / SIMPLE CREATE
# ---------------------------------------------------------------------
class PurchaseCreate(BaseModel):
    supplier_id: int
    items: List[PurchaseItemCreate]
    notes: Optional[str] = None


class PurchaseResponse(BaseModel):
    id: int
    purchase_number: str
    supplier_id: int
    total_amount: Decimal
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
