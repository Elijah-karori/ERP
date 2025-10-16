"""
Setup script to add suppliers with scraper configuration
Run with: python -m app.scripts.setup_suppliers
"""
from app.core.database import SessionLocal
from app.models.inventory import Supplier

def setup_suppliers():
    """Add suppliers to database"""
    db = SessionLocal()
    
    suppliers_data = [
        {
            "name": "CPTechMall",
            "website": "https://cptechmall.com",
            "contact_email": "info@cptechmall.com",
            "scraper_class": "CPTechMallScraper",
            "is_active": True
        },
        {
            "name": "Nile Computers",
            "website": "https://nilecomputers.co.ke",
            "contact_email": "info@nilecomputers.co.ke",
            "scraper_class": "NileComputersScraper",
            "is_active": True
        },
        {
            "name": "CTC Solutions",
            "website": "https://ctcsolutions.co.ke",
            "contact_email": "info@ctcsolutions.co.ke",
            "scraper_class": "CTCSolutionsScraper",
            "is_active": True
        }
    ]
    
    for supplier_data in suppliers_data:
        # Check if supplier exists
        existing = db.query(Supplier).filter(
            Supplier.name == supplier_data["name"]
        ).first()
        
        if not existing:
            supplier = Supplier(**supplier_data)
            db.add(supplier)
            print(f"✓ Added supplier: {supplier_data['name']}")
        else:
            print(f"→ Supplier already exists: {supplier_data['name']}")
    
    db.commit()
    print("\n✅ Suppliers setup complete!")
    db.close()

if __name__ == "__main__":
    setup_suppliers()
