from pydantic import BaseModel, ConfigDict, EmailStr
from typing import Optional, List
from datetime import datetime

# ------------------- Permission -------------------
class PermissionBase(BaseModel):
    name: str
    description: Optional[str] = None

class Permission(PermissionBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"


class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    password: str
    role_ids: list[int] | None = None

# ------------------- Role -------------------
class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None

class RoleCreate(RoleBase):
    permissions: Optional[List[int]] = []

class Role(RoleBase):
    id: int
    permissions: List[Permission] = []
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)





# ------------------- User -------------------
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None

class UserCreate(UserBase):
    password: str
    role_ids: Optional[List[int]] = []

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None
    role_ids: Optional[List[int]] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    roles: List[Role] = []
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class UserListResponse(BaseModel):
    users: List[UserResponse]
    model_config = ConfigDict(from_attributes=True)

# ---------------------------------------------------------------------
# Output schema for responses
# ---------------------------------------------------------------------
class MenuItem(BaseModel):
    key: str
    label: str
    path: str

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    menus: Optional[List[MenuItem]] = []

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True  # for ORM compatibility (SQLAlchemy models)


'''
before 
class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None
    permissions: List[str] = []

class RoleCreate(RoleBase):
    pass

class Role(RoleBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None

class UserCreate(UserBase):
    password: str
    role_ids: List[int] = []

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None
    role_ids: Optional[List[int]] = None

    class Role(RoleBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


'''
class User(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    roles: List[Role] = []
    created_at: datetime
    
    class Config:
        from_attributes = True

    





