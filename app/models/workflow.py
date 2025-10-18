# =====================================================================
# FILE: app/models/workflow.py
# PURPOSE: Generic approval & workflow engine (state-machine-based)
# =====================================================================

from sqlalchemy import (
    Column, Integer, String, ForeignKey, Text,
    DateTime, Enum, func
)
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum


# -------------------------------------------------------------
# ENUMS
# -------------------------------------------------------------
class WorkflowStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    completed = "completed"


class WorkflowActionType(str, enum.Enum):
    approve = "approve"
    reject = "reject"
    comment = "comment"


# -------------------------------------------------------------
# WORKFLOW DEFINITIONS
# -------------------------------------------------------------
class WorkflowDefinition(Base):
    """Defines reusable workflow templates like BOM approval, HR leave, etc."""
    __tablename__ = "workflow_definitions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    model_name = Column(String, nullable=False)  # e.g. 'Task', 'Payout'
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    stages = relationship(
        "WorkflowStage",
        back_populates="workflow",
        cascade="all, delete-orphan",
        order_by="WorkflowStage.order_index"
    )
    instances = relationship("WorkflowInstance", back_populates="workflow")


# -------------------------------------------------------------
# WORKFLOW STAGES
# -------------------------------------------------------------
class WorkflowStage(Base):
    """Defines each approval level (Manager, HR, Finance...)"""
    __tablename__ = "workflow_stages"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflow_definitions.id", ondelete="CASCADE"))
    name = Column(String, nullable=False)
    order_index = Column(Integer, nullable=False)
    required_role = Column(String, nullable=False)
    next_stage_id = Column(Integer, ForeignKey("workflow_stages.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workflow = relationship("WorkflowDefinition", back_populates="stages")
    next_stage = relationship("WorkflowStage", remote_side=[id])
    instances = relationship("WorkflowInstance", back_populates="current_stage")


# -------------------------------------------------------------
# WORKFLOW INSTANCES
# -------------------------------------------------------------
class WorkflowInstance(Base):
    """Tracks the approval state of a single request (BOM, Leave, etc.)"""
    __tablename__ = "workflow_instances"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflow_definitions.id", ondelete="CASCADE"))
    related_model = Column(String, nullable=False)
    related_id = Column(Integer, nullable=False)
    current_stage_id = Column(Integer, ForeignKey("workflow_stages.id", ondelete="SET NULL"))
    status = Column(Enum(WorkflowStatus), default=WorkflowStatus.pending)
    initiated_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    workflow = relationship("WorkflowDefinition", back_populates="instances")
    current_stage = relationship("WorkflowStage", back_populates="instances")
    actions = relationship("WorkflowAction", back_populates="instance", cascade="all, delete-orphan")

    initiator = relationship("User", backref="initiated_workflows")


# -------------------------------------------------------------
# WORKFLOW ACTIONS (Audit trail)
# -------------------------------------------------------------
class WorkflowAction(Base):
    """Stores all approval/rejection/comment events for each instance."""
    __tablename__ = "workflow_actions"

    id = Column(Integer, primary_key=True, index=True)
    instance_id = Column(Integer, ForeignKey("workflow_instances.id", ondelete="CASCADE"))
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(Enum(WorkflowActionType), nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    instance = relationship("WorkflowInstance", back_populates="actions")
    user = relationship("User")
