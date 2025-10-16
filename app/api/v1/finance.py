from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import require_permissions
from app.models.user import User
from app.schemas.finance import (
    BOMVariance, VarianceApproval,
    ProjectFinancials as ProjectFinancialsSchema
)
from app.services.finance_service import FinanceService

router = APIRouter()

@router.get("/variances/pending", response_model=List[BOMVariance])
async def get_pending_variances(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["finance:read"]))
):
    """Get all pending variance approvals"""
    variances = FinanceService.get_pending_variances(db, limit)
    return variances

@router.post("/variances/approve")
async def approve_variance(
    approval: VarianceApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["finance:write"]))
):
    """Approve or reject a BOM variance"""
    try:
        variance = FinanceService.approve_variance(
            db,
            approval.variance_id,
            current_user.id,
            approval.approved,
            approval.notes
        )
        return {
            "status": "success",
            "variance_id": variance.id,
            "approved": variance.approved
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/projects/{project_id}/financials", response_model=ProjectFinancialsSchema)
async def get_project_financials(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["finance:read", "projects:read"]))
):
    """Get detailed financial metrics for a project"""
    try:
        financials = FinanceService.calculate_project_financials(db, project_id)
        return financials
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/tasks/{task_id}/detect-variances")
async def detect_task_variances(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["finance:write"]))
):
    """Detect and create variance records for a completed task"""
    variances = FinanceService.detect_variances(db, task_id)
    return {
        "status": "success",
        "variances_detected": len(variances),
        "variances": [{"id": v.id, "variance_cost": float(v.variance_cost)} for v in variances]
    }
