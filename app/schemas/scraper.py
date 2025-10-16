from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class ScraperRunBase(BaseModel):
    supplier_id: int

class ScraperRun(ScraperRunBase):
    id: int
    status: str
    products_scraped: int
    products_updated: int
    products_added: int
    error_message: Optional[str]
    execution_time: Optional[float]
    started_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class PriceHistory(BaseModel):
    id: int
    product_id: int
    old_price: float
    new_price: float
    price_change: float
    price_change_percent: float
    recorded_at: datetime
    
    class Config:
        from_attributes = True