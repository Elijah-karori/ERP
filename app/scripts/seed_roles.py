"""
Seed initial roles with permissions
Run with: python -m app.scripts.seed_roles
"""
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.user import Role

# Permission definitions
PERMISSIONS = {
    "admin": [
        "users:read", "users:write", "users:delete",
        "projects:read", "projects:write", "projects:delete",
        "tasks:read", "tasks:write", "tasks:delete", "tasks:assign",
        "inventory:read", "inventory:write", "inventory:delete",
        "finance:read", "finance:write", "finance:delete",
        "marketing:read", "marketing:write", "marketing:delete",
        "reports:view"
    ],
    "finance": [
        "projects:read",
        "tasks:read",
        "inventory:read",
        "finance:read", "finance:write",
        "reports:view"
    ],
    "procurement": [
        "inventory:read", "inventory:write",
        "finance:read",
        "suppliers:read", "suppliers:write"
    ],
    "technician": [
        "tasks:read", "tasks:update_own",
        "inventory:read"
    ],
    "marketing": [
        "leads:read", "leads:write",
        "campaigns:read", "campaigns:write",
        "projects:read"
    ],
    "customer": [
        "projects:read_own",
        "invoices:read_own"
    ]
}

from typing import Any

def seed_roles():
    db = SessionLocal()
    try:
        for role_name, permissions in PERMISSIONS.items():
            # Check if role exists
            existing_role: Any = db.query(Role).filter(Role.name == role_name).first()
            if not existing_role:
                role = Role(
                    name=role_name,
                    description=f"{role_name.capitalize()} role with predefined permissions",
                    permissions=permissions
                )
                db.add(role)
                print(f"✓ Created role: {role_name}")
            else:
                # Update permissions if role exists
                existing_role.permissions = permissions  # Assign permissions directly
                print(f"✓ Updated role: {role_name}")
        
        db.commit()
        print("\n✅ Roles seeded successfully!")
        
    except Exception as e:
        print(f"❌ Error seeding roles: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    seed_roles()