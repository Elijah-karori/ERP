from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class TaskItemBase(BaseModel):
    product_id: int
    quantity_required: int

class TaskItemCreate(TaskItemBase):
    pass

class TaskItem(TaskItemBase):
    id: int
    task_id: int
    quantity_used: int
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    scheduled_date: Optional[datetime] = None

class TaskCreate(TaskBase):
    project_id: int
    technician_id: Optional[int] = None
    items: List[TaskItemCreate] = []

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    technician_id: Optional[int] = None
    scheduled_date: Optional[datetime] = None
    notes: Optional[str] = None

class TaskUpdateBOM(BaseModel):
    items: List[dict]  # [{product_id: int, quantity_used: int}]

class Task(TaskBase):
    id: int
    project_id: int
    technician_id: Optional[int]
    status: TaskStatus
    bom_approved: bool
    created_at: datetime
    items: List[TaskItem] = []
    
    class Config:
        from_attributes = True