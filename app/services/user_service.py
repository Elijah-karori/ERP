from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, user_roles
from app.schemas.user import UserCreate, UserUpdate
from app.core.security import get_password_hash
from typing import List, Optional
from datetime import datetime


# ---------------- CREATE ----------------
def create_user(db: Session, user_in: UserCreate) -> User:
    """Create new user with role assignments."""
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        phone=user_in.phone,
        hashed_password=get_password_hash(user_in.password)
    )

    db.add(user)
    db.flush()  # Assigns user.id before commit

    if user_in.role_ids:
        for role_id in user_in.role_ids:
            db.execute(user_roles.insert().values(user_id=user.id, role_id=role_id))

    db.commit()
    db.refresh(user)
    return user


# ---------------- READ ----------------
def list_users(db: Session) -> List[User]:
    """Return all active users."""
    return db.query(User).filter(User.is_active == True).all()


# -----------------------------------------------------------------------------
# GET USER
# -----------------------------------------------------------------------------

def get_user(
    db: Session,
    user_id: Optional[int] = None,
    email: Optional[str] = None
) -> Optional[User]:
    """Retrieve user by ID or email."""
    query = db.query(User)
    if user_id:
        user = query.filter(User.id == user_id, User.is_active == True).first
    elif email:
        print(User)
        user = query.filter(User.email == email, User.is_active == True).first()
    else:
        raise HTTPException(status_code=400, detail="Missing user identifier")

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


# ---------------- UPDATE ----------------
def update_user(db: Session, user_id: int, user_in: UserUpdate) -> User:
    """Update user info and roles."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    data = user_in.model_dump(exclude_unset=True)
    role_ids = data.pop("role_ids", None)

    for field, value in data.items():
        setattr(user, field, value)

    # Update roles if provided
    if role_ids is not None:
        db.execute(user_roles.delete().where(user_roles.c.user_id == user.id))
        for role_id in role_ids:
            db.execute(user_roles.insert().values(user_id=user.id, role_id=role_id))

    db.commit()
    db.refresh(user)
    return user


# ---------------- SOFT DELETE ----------------
def soft_delete_user(db: Session, user_id: int):
    """Soft delete (deactivate) a user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=400, detail="User already inactive")

    user.is_active = False
    if hasattr(user, "deleted_at"):
        user.deleted_at = datetime.utcnow()

    db.commit()
    return {"detail": f"User '{user.full_name}' deactivated successfully"}


# ---------------- RESTORE ----------------
def restore_user(db: Session, user_id: int):
    """Re-enable soft-deleted user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_active:
        raise HTTPException(status_code=400, detail="User already active")

    user.is_active = True
    if hasattr(user, "deleted_at"):
        user.deleted_at = None

    db.commit()
    db.refresh(user)
    return {"detail": f"User '{user.full_name}' restored successfully"}

def get_user_menus(user: User):
    """
    Build menus/modules visible to user based on role names or permissions.
    Return a list of menu dicts: {"key": "finance", "label": "Finance", "path": "/finance", "permissions": [...]}
    """
    # Basic default dashboard menu
    menus = [{"key": "dashboard", "label": "Dashboard", "path": "/"}]

    role_names = set()
    if hasattr(user, "roles") and user.roles:
        role_names.update([r.name for r in user.roles])
    if getattr(user, "role", None):
        role_names.add(user.role)

    # role -> menus mapping
    role_map = {
        "admin": ["projects", "tasks", "inventory", "finance", "hr", "marketing", "procurement", "technicians"],
        "finance": ["finance", "projects", "customers"],
        "procurements": ["procurement", "inventory", "suppliers"],
        "technician": ["tasks", "projects", "technician_kpi"],
        "customer": ["projects", "invoices"],
        "marketing": ["marketing", "leads"]
    }

    aggregated = set()
    for r in role_names:
        aggregated.update(role_map.get(r, []))

    for item in sorted(list(aggregated)):
        menus.append({"key": item, "label": item.replace("_", " ").title(), "path": f"/{item}"})

    return menus