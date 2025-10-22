from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import require_permissions, get_current_user
from app.models.user import User
from app.models.user import User as UserModel
from app.schemas.finance import (
    BOMVariance, VarianceApproval,
    ProjectFinancials as ProjectFinancialsSchema,
    ProjectFinancialsOut,BOMVarianceApprovalRequest,BOMVarianceOut
)
from app.services.finance_service import FinanceService

router = APIRouter()

# Trigger variance detection for a task
@router.post("/tasks/{task_id}/detect-variances", response_model=List[BOMVarianceOut])
def detect_bom_variances(task_id: int, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    try:
        return FinanceService.detect_variances(db, task_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/variances/{variance_id}/approve", response_model=BOMVarianceOut)
def approve_bom_variance(variance_id: int, data: BOMVarianceApprovalRequest, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    # Role enforcement: only finance/admin allowed (change as per your RBAC)
    user_roles = [r.name for r in getattr(current_user, "roles", [])] if hasattr(current_user, "roles") else [getattr(current_user, "role", None)]
    if not (("finance" in user_roles) or getattr(current_user, "is_superuser", False) or ("admin" in user_roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to approve variances")

    try:
        return FinanceService.approve_variance(db=db, variance_id=variance_id, approver_id=data.approver_id, approved=data.approved, notes=data.notes)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/variances/pending", response_model=List[BOMVarianceOut])
def get_pending_variances(limit: int = 50, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    # Role enforcement: finance/admin/procurement
    user_roles = [r.name for r in getattr(current_user, "roles", [])] if hasattr(current_user, "roles") else [getattr(current_user, "role", None)]
    if not (("finance" in user_roles) or getattr(current_user, "is_superuser", False) or ("admin" in user_roles) or ("procurements" in user_roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    return FinanceService.get_pending_variances(db, limit)

@router.get("/projects/{project_id}/financials", response_model=ProjectFinancialsOut)
def get_project_financials(project_id: int, db: Session = Depends(get_db), current_user: UserModel = Depends(get_current_user)):
    # basic role check (finance/admin)
    user_roles = [r.name for r in getattr(current_user, "roles", [])] if hasattr(current_user, "roles") else [getattr(current_user, "role", None)]
    if not (("finance" in user_roles) or getattr(current_user, "is_superuser", False) or ("admin" in user_roles)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    try:
        return FinanceService.calculate_project_financials(db, project_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
        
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
