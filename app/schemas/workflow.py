# =====================================================================
# FILE: app/schemas/workflow.py
# =====================================================================
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


# ------------------------------------------------------------
# ENUMS
# ------------------------------------------------------------
class WorkflowStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    completed = "completed"


class WorkflowActionType(str, Enum):
    approve = "approve"
    reject = "reject"
    comment = "comment"


# ------------------------------------------------------------
# STAGE SCHEMAS
# ------------------------------------------------------------
class WorkflowStageBase(BaseModel):
    name: str
    order_index: int
    required_role: str


class WorkflowStageCreate(WorkflowStageBase):
    next_stage_id: Optional[int] = None


class WorkflowStageRead(WorkflowStageBase):
    id: int
    next_stage_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ------------------------------------------------------------
# DEFINITION SCHEMAS
# ------------------------------------------------------------
class WorkflowDefinitionBase(BaseModel):
    name: str
    description: Optional[str] = None
    model_name: str


class WorkflowDefinitionCreate(WorkflowDefinitionBase):
    stages: List[WorkflowStageCreate]


class WorkflowDefinitionRead(WorkflowDefinitionBase):
    id: int
    created_at: datetime
    stages: List[WorkflowStageRead]

    class Config:
        from_attributes = True


# ------------------------------------------------------------
# INSTANCE SCHEMAS
# ------------------------------------------------------------
class WorkflowInstanceCreate(BaseModel):
    workflow_id: int
    related_model: str
    related_id: int
    initiated_by: int


class WorkflowInstanceRead(BaseModel):
    id: int
    workflow_id: int
    related_model: str
    related_id: int
    status: WorkflowStatus
    created_at: datetime
    updated_at: Optional[datetime]
    current_stage_id: Optional[int]

    class Config:
        from_attributes = True


# ------------------------------------------------------------
# ACTION SCHEMAS
# ------------------------------------------------------------
class WorkflowActionCreate(BaseModel):
    instance_id: int
    action: WorkflowActionType
    comment: Optional[str] = None
    user_id: int


class WorkflowActionRead(BaseModel):
    id: int
    instance_id: int
    user_id: int
    action: WorkflowActionType
    comment: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
