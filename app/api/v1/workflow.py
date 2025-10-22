# =====================================================================
# FILE: app/api/v1/workflow.py
# =====================================================================
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.workflow import (
    WorkflowDefinitionCreate, WorkflowInstanceCreate, WorkflowActionCreate,
    WorkflowDefinitionRead, WorkflowInstanceRead
)
from app.services import workflow_service
from app.core.deps import get_current_user, get_current_active_user
# =====================================================================
# FILE: app/api/v1/workflows.py
# =====================================================================

#from app.db.session import get_db
#from app.dependencies.auth import get_current_user
from app.models.workflow import WorkflowActionType
from app.services.workflow_service import WorkflowService

router = APIRouter()

@router.post("/{instance_id}/approve")
def approve_instance(instance_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return WorkflowService.advance_stage(db, related_model="", related_id=instance_id, actor_id=user.id, action="approve")

@router.post("/{instance_id}/reject")
def reject_instance(instance_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return WorkflowService.advance_stage(db, related_model="", related_id=instance_id, actor_id=user.id, action="reject")

@router.get("/pending")
def list_pending_instances(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Fetch all pending workflows matching user role"""
    from app.models.workflow import WorkflowInstance, WorkflowStage, WorkflowStatus
    return (
        db.query(WorkflowInstance)
        .join(WorkflowStage, WorkflowInstance.current_stage_id == WorkflowStage.id)
        .filter(WorkflowStage.required_role == user.role, WorkflowInstance.status == WorkflowStatus.pending)
        .all()
    )
