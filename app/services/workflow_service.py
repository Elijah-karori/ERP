# =====================================================================
# FILE: app/services/workflow_service.py
# =====================================================================
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.workflow import (
    WorkflowDefinition, WorkflowStage,
    WorkflowInstance, WorkflowAction,
    WorkflowStatus, WorkflowActionType
)
from app.schemas.workflow import (
    WorkflowDefinitionCreate, WorkflowInstanceCreate, WorkflowActionCreate
)


# ------------------------------------------------------------
# CREATE WORKFLOW DEFINITION
# ------------------------------------------------------------
def create_workflow_definition(db: Session, data: WorkflowDefinitionCreate):
    workflow = WorkflowDefinition(
        name=data.name,
        description=data.description,
        model_name=data.model_name,
    )
    db.add(workflow)
    db.flush()  # so workflow.id is available

    stages = []
    for stage_data in data.stages:
        stage = WorkflowStage(
            workflow_id=workflow.id,
            name=stage_data.name,
            order_index=stage_data.order_index,
            required_role=stage_data.required_role,
            next_stage_id=stage_data.next_stage_id,
        )
        db.add(stage)
        stages.append(stage)

    db.commit()
    db.refresh(workflow)
    return workflow


# ------------------------------------------------------------
# START NEW WORKFLOW INSTANCE
# ------------------------------------------------------------
def start_workflow_instance(db: Session, data: WorkflowInstanceCreate):
    workflow = db.query(WorkflowDefinition).filter(WorkflowDefinition.id == data.workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Get first stage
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
        status=WorkflowStatus.pending
    )

    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


# ------------------------------------------------------------
# HANDLE APPROVE / REJECT / COMMENT
# ------------------------------------------------------------
def perform_workflow_action(db: Session, data: WorkflowActionCreate):
    instance = db.query(WorkflowInstance).filter(WorkflowInstance.id == data.instance_id).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instance not found")

    action = WorkflowAction(
        instance_id=instance.id,
        user_id=data.user_id,
        action=data.action,
        comment=data.comment
    )
    db.add(action)

    # Logic for approval transitions
    if data.action == WorkflowActionType.approve:
        current_stage = instance.current_stage
        next_stage = current_stage.next_stage if current_stage else None
        if next_stage:
            instance.current_stage_id = next_stage.id
            instance.status = WorkflowStatus.pending
        else:
            instance.status = WorkflowStatus.approved

    elif data.action == WorkflowActionType.reject:
        instance.status = WorkflowStatus.rejected

    db.commit()
    db.refresh(instance)
    return instance
