# =====================================================================
# FILE: app/services/workflow_service.py
# =====================================================================
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import datetime
import logging

from app.models.workflow import (
    WorkflowDefinition, WorkflowStage, WorkflowInstance,
    WorkflowAction, WorkflowStatus, WorkflowActionType
)
from app.schemas.workflow import (
    WorkflowDefinitionCreate, WorkflowInstanceCreate, WorkflowActionCreate
)
from app.models.user import User

logger = logging.getLogger(__name__)

class WorkflowService:
    """State-machine workflow manager used by Finance, HR, Procurement, Technicians."""

    # ============================================================
    # CREATE WORKFLOW DEFINITION
    # ============================================================
    @staticmethod
    def create_workflow_definition(db: Session, data: WorkflowDefinitionCreate):
        workflow = WorkflowDefinition(
            name=data.name,
            description=data.description,
            model_name=data.model_name,
        )
        db.add(workflow)
        db.flush()

        for stage_data in data.stages:
            stage = WorkflowStage(
                workflow_id=workflow.id,
                name=stage_data.name,
                order_index=stage_data.order_index,
                required_role=stage_data.required_role,
            )
            db.add(stage)

        db.commit()
        db.refresh(workflow)
        return workflow

    # ============================================================
    # START NEW WORKFLOW INSTANCE
    # ============================================================
    @staticmethod
    def start_workflow_instance(db: Session, data: WorkflowInstanceCreate):
        workflow = db.query(WorkflowDefinition).filter_by(id=data.workflow_id).first()
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow definition not found")

        first_stage = (
            db.query(WorkflowStage)
            .filter(WorkflowStage.workflow_id == workflow.id)
            .order_by(WorkflowStage.order_index.asc())
            .first()
        )

        instance = WorkflowInstance(
            workflow_id=workflow.id,
            related_model=data.related_model,
            related_id=data.related_id,
            current_stage_id=first_stage.id if first_stage else None,
            initiated_by=data.initiated_by,
            status=WorkflowStatus.pending,
        )

        db.add(instance)
        db.commit()
        db.refresh(instance)
        return instance

    # ============================================================
    # PERFORM ACTION (used by /workflows/actions)
    # ============================================================
    @staticmethod
    def perform_workflow_action(db: Session, data: WorkflowActionCreate):
        instance = db.query(WorkflowInstance).filter_by(id=data.instance_id).first()
        if not instance:
            raise HTTPException(status_code=404, detail="Workflow instance not found")

        user = db.query(User).filter_by(id=data.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        current_stage = instance.current_stage
        if current_stage and current_stage.required_role:
            if not WorkflowService._user_has_role(user, current_stage.required_role):
                raise HTTPException(status_code=403, detail=f"User lacks '{current_stage.required_role}' role")

        action_record = WorkflowAction(
            instance_id=instance.id,
            user_id=data.user_id,
            action=data.action,
            comment=data.comment
        )
        db.add(action_record)

        # handle transitions
        WorkflowService._apply_transition(db, instance, data.action)
        db.commit()
        db.refresh(instance)
        return instance

    # ============================================================
    # ADVANCE STAGE (used by domain services)
    # ============================================================
    @staticmethod
    def advance_stage(db: Session, related_model: str, related_id: int, actor_id: int, action: str):
        instance = db.query(WorkflowInstance).filter_by(
            related_model=related_model, related_id=related_id
        ).first()
        if not instance:
            raise HTTPException(status_code=404, detail="Workflow instance not found")

        user = db.query(User).filter_by(id=actor_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        current_stage = instance.current_stage
        if current_stage and not WorkflowService._user_has_role(user, current_stage.required_role):
            raise HTTPException(status_code=403, detail=f"User lacks role '{current_stage.required_role}'")

        # record audit
        action_type = WorkflowActionType.approve if action == "approve" else WorkflowActionType.reject
        db.add(WorkflowAction(
            instance_id=instance.id,
            user_id=actor_id,
            action=action_type,
            comment=f"Auto transition on {related_model}"
        ))

        WorkflowService._apply_transition(db, instance, action_type)
        db.commit()
        db.refresh(instance)
        return instance

    # ============================================================
    # INTERNAL: TRANSITION LOGIC
    # ============================================================
    @staticmethod
    def _apply_transition(db: Session, instance: WorkflowInstance, action: WorkflowActionType):
        current_stage = instance.current_stage
        next_stage = current_stage.next_stage if current_stage else None

        if action == WorkflowActionType.approve:
            if next_stage:
                instance.current_stage_id = next_stage.id
                instance.status = WorkflowStatus.pending
            else:
                instance.status = WorkflowStatus.approved
        elif action == WorkflowActionType.reject:
            instance.status = WorkflowStatus.rejected
        elif action == WorkflowActionType.comment:
            pass  # no state change
        instance.updated_at = datetime.utcnow()

    # ============================================================
    # ROLE CHECK HELPER
    # ============================================================
    @staticmethod
    def _user_has_role(user: User, role_name: str) -> bool:
        if not role_name:
            return True
        if hasattr(user, "roles") and user.roles:
            return any(r.name == role_name for r in user.roles)
        return getattr(user, "role", None) == role_name
