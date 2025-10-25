# =====================================================================
# FILE: app/api/v1/workflows.py
# =====================================================================
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.models.workflow import WorkflowActionType
from app.schemas.workflow import (
    WorkflowActionCreate,
    WorkflowInstanceRead
)
from app.services.workflow_service import WorkflowService
from app.models.user import User

router = APIRouter()


# ============================================================
# APPROVE
# ============================================================
@router.post("/{instance_id}/approve", response_model=WorkflowInstanceRead)
def approve_instance(
    instance_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Approve a workflow instance and move to next stage."""
    try:
        instance = WorkflowService.advance_stage(
            db=db,
            related_model=None,
            related_id=instance_id,
            actor_id=user.id,
            action="approve",
        )
        return instance
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================
# REJECT
# ============================================================
@router.post("/{instance_id}/reject", response_model=WorkflowInstanceRead)
def reject_instance(
    instance_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Reject a workflow instance."""
    try:
        instance = WorkflowService.advance_stage(
            db=db,
            related_model=None,
            related_id=instance_id,
            actor_id=user.id,
            action="reject",
        )
        return instance
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================
# COMMENT
# ============================================================
@router.post("/{instance_id}/comment", response_model=WorkflowInstanceRead)
def comment_on_instance(
    instance_id: int,
    data: WorkflowActionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Add a comment to an active workflow without changing its state."""
    try:
        data.instance_id = instance_id
        data.user_id = user.id
        data.action = WorkflowActionType.comment
        instance = WorkflowService.perform_workflow_action(db, data)
        return instance
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================
# ESCALATE
# ============================================================
@router.post("/{instance_id}/escalate", response_model=WorkflowInstanceRead)
def escalate_instance(
    instance_id: int,
    comment: str = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Escalate a workflow to the next approval level."""
    try:
        instance = WorkflowService.escalate(db, instance_id, user.id, comment)
        return instance
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================
# PENDING (by user)
# ============================================================
@router.get("/pending", response_model=List[WorkflowInstanceRead])
def list_pending_instances(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Fetch all pending workflows assigned to user's roles."""
    try:
        instances = WorkflowService.get_pending_for_user(db, user)
        return instances
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================
# PENDING (by role)
# ============================================================
@router.get("/pending/by-role/{role}", response_model=List[WorkflowInstanceRead])
def list_pending_by_role(
    role: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user)
):
    """Fetch all pending workflows for a specific role."""
    try:
        instances = WorkflowService.get_pending_for_role(db, role)
        return instances
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
