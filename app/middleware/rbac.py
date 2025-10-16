# app/middleware/rbac.py
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.core.deps import get_current_user

def require_permission(permission_name: str):
    """Check if current user has the given permission"""
    def wrapper(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        # Flatten all permissions of all roles
        user_permissions = {p.name for r in current_user.roles for p in r.permissions}
        if permission_name not in user_permissions and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {permission_name}"
            )
        return current_user
    return wrapper

def require_role(role_name: str):
    """Simple role gate"""
    def wrapper(current_user: User = Depends(get_current_user)):
        if role_name not in [r.name for r in current_user.roles] and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {role_name}"
            )
        return current_user
    return wrapper
