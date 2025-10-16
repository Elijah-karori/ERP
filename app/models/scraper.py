from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class ScraperRun(Base):
    """Track scraper execution history"""
    __tablename__ = "scraper_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    
    status = Column(String, nullable=False)  # success, failed, partial
    products_scraped = Column(Integer, default=0)
    products_updated = Column(Integer, default=0)
    products_added = Column(Integer, default=0)
    
    error_message = Column(Text, nullable=True)
    execution_time = Column(Numeric(10, 2), nullable=True)  # seconds
    
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    supplier = relationship("Supplier", backref="scraper_runs")

class ProductPriceHistory(Base):
    """Track product price changes over time"""
    __tablename__ = "product_price_history"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    
    old_price = Column(Numeric(10, 2), nullable=False)
    new_price = Column(Numeric(10, 2), nullable=False)
    price_change = Column(Numeric(10, 2), nullable=False)
    price_change_percent = Column(Numeric(5, 2), nullable=False)
    
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    product = relationship("Product", backref="price_history")