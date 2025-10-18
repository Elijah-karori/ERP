# ======================================================================
# FILE: app/api/v1/auth.py
# ======================================================================
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import Dict

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import (
    create_access_token,
    verify_password,
)
from app.core.config import settings
from app.schemas.auth import Token
from app.schemas.user import UserOut, UserResponse,UserCreate
from app.services import user_service

router = APIRouter()


# ----------------------------------------------------------------------
# LOGIN
# ----------------------------------------------------------------------
@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Authenticate user and return JWT token."""
    print(form_data.username)
    user = user_service.get_user(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user"
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(subject=user.id, expires_delta=access_token_expires)
    refresh_token = create_access_token(
        subject=user.id,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )

    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


# ----------------------------------------------------------------------
# REGISTER
# ----------------------------------------------------------------------
@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    """Register new user."""
    return user_service.create_user(db, user_data)


# ----------------------------------------------------------------------
# CURRENT USER INFO
# ----------------------------------------------------------------------
@router.get("/me", response_model=UserOut)
async def get_me(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Return current logged-in user profile and role-based menu access."""
    if not current_user:
        raise HTTPException(status_code=404, detail="Not Found")

    menus = user_service.get_user_menus(current_user.role)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "menus": menus,
    }
# ----------------------------------------------------------------------
# REFRESH TOKEN
# ----------------------------------------------------------------------
@router.post("/refresh", response_model=Token)
async def refresh_token(
    current_user: dict = Depends(get_current_user),
):
    """Refresh access token using current valid refresh token."""
    new_access_token = create_access_token(
        subject=current_user.id,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": new_access_token, "token_type": "bearer"}
