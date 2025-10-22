# ============================================================================
# FILE: app/models/procurement.py
# ============================================================================
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime, Numeric, Enum, Text, Boolean, func
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base

class ProcurementStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    ORDERED = "ordered"
    DELIVERED = "delivered"
    CLOSED = "closed"

class Purchase(Base):
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, index=True)
    purchase_number = Column(String(50), unique=True, nullable=False)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    request_date = Column(Date, default=datetime.utcnow)
    total_amount = Column(Numeric(12, 2), default=0)
    status = Column(Enum(ProcurementStatus), default=ProcurementStatus.DRAFT)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    supplier = relationship("Supplier", back_populates="purchases")
    requester = relationship("User")
    items = relationship("PurchaseItem", back_populates="purchase", cascade="all, delete-orphan")
    workflow_instances = relationship("WorkflowInstance", back_populates="purchase", cascade="all, delete-orphan")

class PurchaseItem(Base):
    __tablename__ = "purchase_items"

    id = Column(Integer, primary_key=True, index=True)
    purchase_id = Column(Integer, ForeignKey("purchases.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    total_price = Column(Numeric(12, 2), nullable=False)
    notes = Column(Text, nullable=True)

    purchase = relationship("Purchase", back_populates="items")
    product = relationship("Product", back_populates="purchase_items")

# Back relationships for Supplier and Product
from app.models.inventory import Supplier, Product
Supplier.purchases = relationship("Purchase", back_populates="supplier")
Product.purchase_items = relationship("PurchaseItem", back_populates="product")
