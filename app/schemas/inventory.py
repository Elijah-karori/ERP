from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class SupplierBase(BaseModel):
    name: str
    website: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None

class SupplierCreate(SupplierBase):
    scraper_class: Optional[str] = None

class Supplier(SupplierBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    name: str
    sku: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    unit_price: float

class ProductCreate(ProductBase):
    supplier_id: int
    quantity_in_stock: int = 0
    reorder_level: int = 10

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    unit_price: Optional[float] = None
    quantity_in_stock: Optional[int] = None
    reorder_level: Optional[int] = None
    is_active: Optional[bool] = None

class Product(ProductBase):
    id: int
    supplier_id: int
    quantity_in_stock: int
    reorder_level: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True