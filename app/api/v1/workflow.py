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

router = APIRouter()


# ------------------------------------------------------------
# CREATE WORKFLOW TEMPLATE
# ------------------------------------------------------------
@router.post("/definitions", response_model=WorkflowDefinitionRead)
def create_definition(data: WorkflowDefinitionCreate, db: Session = Depends(get_db)):
    return workflow_service.create_workflow_definition(db, data)


# ------------------------------------------------------------
# START NEW WORKFLOW INSTANCE
# ------------------------------------------------------------
@router.post("/instances", response_model=WorkflowInstanceRead)
def start_instance(data: WorkflowInstanceCreate, db: Session = Depends(get_db)):
    return workflow_service.start_workflow_instance(db, data)


# ------------------------------------------------------------
# PERFORM ACTION (APPROVE / REJECT / COMMENT)
# ------------------------------------------------------------
@router.post("/actions", response_model=WorkflowInstanceRead)
def perform_action(data: WorkflowActionCreate, db: Session = Depends(get_db)):
    return workflow_service.perform_workflow_action(db, data)
