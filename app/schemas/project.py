from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class ProjectType(str, Enum):
    APARTMENT = "apartment"
    SINGLE_HOME = "single_home"
    COMMERCIAL = "commercial"

class ProjectStatus(str, Enum):
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ON_HOLD = "on_hold"
    CANCELLED = "cancelled"

class ProjectBase(BaseModel):
    name: str
    project_type: ProjectType
    customer_name: str
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    address: Optional[str] = None
    budget: Optional[float] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[ProjectStatus] = None
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    address: Optional[str] = None
    budget: Optional[float] = None
    actual_cost: Optional[float] = None

class Project(ProjectBase):
    id: int
    status: ProjectStatus
    actual_cost: float
    created_by: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True