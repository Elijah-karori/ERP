from sqlalchemy import Boolean, Column, Date, Integer, String, Numeric, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base

class PurchaseStatus(str, enum.Enum):
    PENDING = "pending"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    CANCELLED = "cancelled"

class Purchase(Base):
    __tablename__ = "purchases"
    
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    
    invoice_number = Column(String, nullable=False, unique=True)
    total = Column(Numeric(10, 2), nullable=False)
    paid = Column(Numeric(10, 2), default=0)
    status = Column(Enum(PurchaseStatus), default=PurchaseStatus.PENDING)
    
    due_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    supplier = relationship("Supplier", back_populates="purchases")
    purchase_items = relationship("PurchaseItem", back_populates="purchase", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="purchase", cascade="all, delete-orphan")
    workflow_instance_id = Column(Integer, ForeignKey("workflow_instances.id", ondelete="SET NULL"))
    workflow_instance = relationship("WorkflowInstance", backref="purchase", uselist=False)
class PurchaseItem(Base):
    __tablename__ = "purchase_items"
    
    id = Column(Integer, primary_key=True, index=True)
    purchase_id = Column(Integer, ForeignKey("purchases.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    
    # Relationships
    purchase = relationship("Purchase", back_populates="purchase_items")
    product = relationship("Product")

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    purchase_id = Column(Integer, ForeignKey("purchases.id", ondelete="CASCADE"), nullable=False)
    
    amount = Column(Numeric(10, 2), nullable=False)
    method = Column(String, nullable=True)  # e.g., "bank_transfer", "mpesa"
    reference = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    
    paid_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    purchase = relationship("Purchase", back_populates="payments")

class CustomerInvoice(Base):
    __tablename__ = "customer_invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    
    invoice_number = Column(String, nullable=False, unique=True)
    amount = Column(Numeric(10, 2), nullable=False)
    paid = Column(Numeric(10, 2), default=0)
    due_date = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="customer_invoices")


class BOMVariance(Base):
    """Track material usage variances for finance approval"""
    __tablename__ = "bom_variances"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    
    expected_qty = Column(Integer, nullable=False)
    actual_qty = Column(Integer, nullable=False)
    variance_qty = Column(Integer, nullable=False)
    variance_cost = Column(Numeric(10, 2), nullable=False)
    variance_percent = Column(Numeric(5, 2), nullable=False)
    
    approved = Column(Boolean, default=False)
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    task = relationship("Task", backref="variances")
    product = relationship("Product")
    approver = relationship("User")
    workflow_instance_id = Column(Integer, ForeignKey("workflow_instances.id", ondelete="SET NULL"))
    workflow_instance = relationship("WorkflowInstance", backref="bom_variance", uselist=False)
class TechnicianKPI(Base):
    """Track technician performance metrics"""
    __tablename__ = "technician_kpis"
    
    id = Column(Integer, primary_key=True, index=True)
    technician_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    
    # Raw metrics
    tasks_assigned = Column(Integer, default=0)
    tasks_completed = Column(Integer, default=0)
    tasks_on_time = Column(Integer, default=0)
    first_time_fixes = Column(Integer, default=0)
    
    # Calculated percentages
    completion_rate = Column(Numeric(5, 2), default=0)
    on_time_rate = Column(Numeric(5, 2), default=0)
    ftfr = Column(Numeric(5, 2), default=0)
    avg_variance_pct = Column(Numeric(5, 2), default=0)
    csat_score = Column(Numeric(5, 2), nullable=True)
    
    # Overall score and level
    total_score = Column(Numeric(5, 2), default=0)
    altitude_level = Column(Integer, default=1)  # 1-5
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    technician = relationship("User", backref="kpi_records")

class ProjectFinancials(Base):
    """Track project financial performance"""
    __tablename__ = "project_financials"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Cost breakdown
    material_cost = Column(Numeric(10, 2), default=0)
    labor_cost = Column(Numeric(10, 2), default=0)
    overhead_cost = Column(Numeric(10, 2), default=0)
    total_cost = Column(Numeric(10, 2), default=0)
    
    # Revenue and margin
    revenue = Column(Numeric(10, 2), default=0)
    gross_margin = Column(Numeric(10, 2), default=0)
    margin_percent = Column(Numeric(5, 2), default=0)
    
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project", backref="financials", uselist=False)

class CustomerSatisfaction(Base):
    """Track customer satisfaction ratings"""
    __tablename__ = "customer_satisfaction"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    technician_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    rating = Column(Integer, nullable=False)  # 1-5 scale
    feedback = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    task = relationship("Task", backref="satisfaction")
    technician = relationship("User")

