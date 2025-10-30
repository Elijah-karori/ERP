# =====================================================================
# FILE: app/services/workflow_service.py
# =====================================================================
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import datetime
import logging
from app.models.hr import EmployeeProfile
from app.models.user import User

from app.models.workflow import (
    WorkflowDefinition, WorkflowStage, WorkflowInstance,
    WorkflowAction, WorkflowStatus, WorkflowActionType
)
from app.schemas.workflow import ( WorkflowDefinitionCreate, WorkflowInstanceCreate, WorkflowActionCreate
)
from app.models.user import User

logger = logging.getLogger(__name__)

class WorkflowService:
    """Enhanced Workflow Manager supporting multi-role approvals and escalations."""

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
            db.add(WorkflowStage(
                workflow_id=workflow.id,
                name=stage_data.name,
                order_index=stage_data.order_index,
                required_role=stage_data.required_role,
            ))

        db.commit()
        db.refresh(workflow)
        return workflow

    # ============================================================
    # START NEW INSTANCE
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
    # PERFORM ACTION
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

        # Create audit log
        action_record = WorkflowAction(
            instance_id=instance.id,
            user_id=data.user_id,
            action=data.action,
            comment=data.comment
        )
        db.add(action_record)

        # Handle transitions
        WorkflowService._apply_transition(db, instance, data.action)
        db.commit()
        db.refresh(instance)
        return instance

    # ============================================================
    # ESCALATE (NEW)
    # ============================================================
    @staticmethod
    def escalate(db: Session, instance_id: int, user_id: int, comment: str = None):
        """Escalate workflow to next senior role."""
        instance = db.query(WorkflowInstance).filter_by(id=instance_id).first()
        if not instance:
            raise HTTPException(status_code=404, detail="Workflow instance not found")

        user = db.query(User).filter_by(id=user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        current_stage = instance.current_stage
        next_stage = current_stage.next_stage if current_stage else None

        if not next_stage:
            raise HTTPException(status_code=400, detail="No higher stage to escalate to")

        db.add(WorkflowAction(
            instance_id=instance.id,
            user_id=user_id,
            action=WorkflowActionType.escalate,
            comment=comment or "Escalated to next level"
        ))

        instance.current_stage_id = next_stage.id
        instance.status = WorkflowStatus.pending
        instance.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(instance)
        return instance

    # ============================================================
    # FETCH PENDING FOR ROLE/USER (for overlay dashboards)
    # ============================================================
    @staticmethod
    def get_pending_for_role(db: Session, role: str):
        """Return all pending instances where the next stage requires this role."""
        return db.query(WorkflowInstance).join(WorkflowStage).filter(
            WorkflowInstance.status == WorkflowStatus.pending,
            WorkflowStage.required_role == role
        ).all()

    @staticmethod
    def get_pending_for_user(db: Session, user: User):
        """Return all pending workflows for user's roles."""
        roles = [r.name for r in getattr(user, "roles", [])] or [user.role]
        return db.query(WorkflowInstance).join(WorkflowStage).filter(
            WorkflowInstance.status == WorkflowStatus.pending,
            WorkflowStage.required_role.in_(roles)
        ).all()

    # ============================================================
    # INTERNAL TRANSITION LOGIC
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
                if action == WorkflowActionType.approve:
                    if next_stage:
                        instance.current_stage_id = next_stage.id
                        instance.status = WorkflowStatus.pending
                    else:
                        # Final approval
                        instance.status = WorkflowStatus.approved

                        # ✅ Unlock employee on final approval
                        if instance.related_model == "EmployeeProfile":
                            profile = db.query(EmployeeProfile).filter(EmployeeProfile.id == instance.related_id).first()
                            if profile:
                                profile.is_active = True
                                user = db.query(User).filter(User.id == profile.user_id).first()
                                if user:
                                    user.is_employee = True
                                    logger.info(f"Employee '{user.full_name}' activated via workflow approval")
        elif action == WorkflowActionType.reject:
            instance.status = WorkflowStatus.rejected
        elif action == WorkflowActionType.comment:
            pass  # no state change
        elif action == WorkflowActionType.escalate:
            instance.status = WorkflowStatus.pending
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

