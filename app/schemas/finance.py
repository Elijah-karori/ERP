from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal
from enum import Enum


# -------------------------------
# ENUMS
# -------------------------------
class PurchaseStatus(str, Enum):
    PENDING = "pending"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    CANCELLED = "cancelled"


# -------------------------------
# PURCHASES
# -------------------------------
class PurchaseItemBase(BaseModel):
    product_id: int
    quantity: int
    unit_price: Decimal


class PurchaseItemCreate(PurchaseItemBase):
    pass


class PurchaseItem(PurchaseItemBase):
    id: int

    class Config:
        from_attributes = True


class PaymentBase(BaseModel):
    amount: Decimal
    method: Optional[str] = None
    reference: Optional[str] = None
    notes: Optional[str] = None


class PaymentCreate(PaymentBase):
    purchase_id: int


class Payment(PaymentBase):
    id: int
    purchase_id: int
    paid_at: datetime

    class Config:
        from_attributes = True


class PurchaseBase(BaseModel):
    supplier_id: int
    invoice_number: str
    total: Decimal
    paid: Optional[Decimal] = 0 # type: ignore
    status: Optional[PurchaseStatus] = PurchaseStatus.PENDING
    due_date: Optional[datetime] = None
    notes: Optional[str] = None


class PurchaseCreate(PurchaseBase):
    items: List[PurchaseItemCreate] = []


class PurchaseUpdate(BaseModel):
    paid: Optional[Decimal] = None
    status: Optional[PurchaseStatus] = None
    notes: Optional[str] = None


class Purchase(PurchaseBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    purchase_items: List[PurchaseItem] = []
    payments: List[Payment] = []

    class Config:
        from_attributes = True


# -------------------------------
# CUSTOMER INVOICES
# -------------------------------
class CustomerInvoiceBase(BaseModel):
    project_id: int
    invoice_number: str
    amount: Decimal
    paid: Optional[Decimal] = 0 # type: ignore
    due_date: Optional[datetime] = None


class CustomerInvoiceCreate(CustomerInvoiceBase):
    pass


class CustomerInvoice(CustomerInvoiceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# -------------------------------
# CUSTOMER SATISFACTION
# -------------------------------
class CustomerSatisfactionBase(BaseModel):
    task_id: int
    technician_id: int
    rating: int
    feedback: Optional[str] = None



class BOMVarianceBase(BaseModel):
    task_id: int
    product_id: int
    expected_qty: int
    actual_qty: int
    variance_qty: int
    variance_cost: Decimal
    variance_percent: Decimal
    approval_notes: Optional[str] = None


class BOMVarianceCreate(BOMVarianceBase):
    pass

class BOMVariance(BOMVarianceBase):
    id: int
    variance_qty: int
    variance_cost: Decimal
    variance_percent: Decimal
    approved: bool
    approver_id: Optional[int]
    #approval_notes: Optional[str]
    created_at: datetime
    approved_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class BOMVarianceOut(BOMVarianceBase):
    id: int
    approved: bool
    approver_id: Optional[int] = None
    created_at: datetime
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class BOMVarianceApprovalRequest(BaseModel):
    approved: bool
    approver_id: int
    notes: Optional[str] = None


class VarianceApproval(BaseModel):
    variance_id: int
    approved: bool
    notes: Optional[str] = None

class TechnicianKPIBase(BaseModel):
    technician_id: int
    period_start: date
    period_end: date

class TechnicianKPI(TechnicianKPIBase):
    id: int
    tasks_assigned: int
    tasks_completed: int
    tasks_on_time: int
    first_time_fixes: int
    completion_rate: Decimal
    on_time_rate: Decimal
    ftfr: Decimal
    avg_variance_pct: Decimal
    csat_score: Optional[Decimal]
    total_score: Decimal
    altitude_level: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class ProjectFinancialsBase(BaseModel):
    project_id: int

class ProjectFinancials(ProjectFinancialsBase):
    id: int
    material_cost: Decimal
    labor_cost: Decimal
    overhead_cost: Decimal
    total_cost: Decimal
    revenue: Decimal
    gross_margin: Decimal
    margin_percent: Decimal
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ProjectFinancialsOut(BaseModel):
    project_id: int
    material_cost: Decimal
    labor_cost: Decimal
    overhead_cost: Decimal
    total_cost: Decimal
    revenue: Decimal
    gross_margin: Decimal
    margin_percent: Decimal
    updated_at: datetime

    class Config:
        from_attributes = True

class CustomerSatisfactionCreate(BaseModel):
    task_id: int
    rating: int = Field(ge=1, le=5)
    feedback: Optional[str] = None

class CustomerSatisfaction(CustomerSatisfactionCreate):
    id: int
    technician_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True