"""
Create first admin user
Run with: python -m app.scripts.create_admin
"""
from getpass import getpass
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.user import User, Role

def create_admin():
    db = SessionLocal()
    try:
        # Check if admin role exists
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if not admin_role:
            print("❌ Admin role not found. Run seed_roles first:")
            print("   python -m app.scripts.seed_roles")
            return
        
        print("Create Admin User")
        print("-" * 40)
        email = input("Email: ")
        
        # Check if user exists
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            print(f"❌ User with email {email} already exists!")
            return
        
        full_name = input("Full Name: ")
        phone = input("Phone (optional): ")
        password = getpass("Password: ")
        password_confirm = getpass("Confirm Password: ")
        
        if password != password_confirm:
            print("❌ Passwords don't match!")
            return
        
        if len(password) < 8:
            print("❌ Password must be at least 8 characters!")
            return
        
        # Create admin user
        admin_user = User(
            email=email,
            full_name=full_name,
            phone=phone if phone else None,
            hashed_password=get_password_hash(password),
            is_active=True,
            is_superuser=True
        )
        admin_user.roles.append(admin_role)
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print("\n✅ Admin user created successfully!")
        print(f"   ID: {admin_user.id}")
        print(f"   Email: {admin_user.email}")
        print(f"   Roles: {[r.name for r in admin_user.roles]}")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    create_admin()