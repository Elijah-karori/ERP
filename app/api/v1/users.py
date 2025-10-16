from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import user_service
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user_in: UserCreate, db: Session = Depends(get_db)):
    return user_service.create_user(db, user_in)


@router.get("/", response_model=UserListResponse)
def list_users(db: Session = Depends(get_db)):
    users = user_service.list_users(db)
    return {"users": users}


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return user_service.get_user(db, user_id)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_in: UserUpdate, db: Session = Depends(get_db)):
    return user_service.update_user(db, user_id, user_in)


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def soft_delete_user(user_id: int, db: Session = Depends(get_db)):
    return user_service.soft_delete_user(db, user_id)


@router.post("/{user_id}/restore", status_code=status.HTTP_200_OK)
def restore_user(user_id: int, db: Session = Depends(get_db)):
    return user_service.restore_user(db, user_id)
