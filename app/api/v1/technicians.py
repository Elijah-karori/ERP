from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date, timedelta
from app.core.database import get_db
from app.core.deps import require_permissions, get_current_active_user
from app.models.user import User
from app.schemas.finance import (
    TechnicianKPI as TechnicianKPISchema,
    CustomerSatisfactionCreate,
    CustomerSatisfaction as CustomerSatisfactionSchema
)
from app.services.technician_service import TechnicianService

router = APIRouter()

@router.get("/{technician_id}/performance", response_model=TechnicianKPISchema)
async def get_technician_performance(
    technician_id: int,
    period_start: date = Query(default=None),
    period_end: date = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get detailed performance KPIs for a technician"""
    # Default to current month if not specified
    if not period_start:
        today = date.today()
        period_start = date(today.year, today.month, 1)
    
    if not period_end:
        period_end = date.today()
    
    try:
        kpis = TechnicianService.calculate_kpis(db, technician_id, period_start, period_end)
        return kpis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/leaderboard", response_model=List[TechnicianKPISchema])
async def get_leaderboard(
    period_start: date = Query(default=None),
    period_end: date = Query(default=None),
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["users:read"]))
):
    """Get top performing technicians leaderboard"""
    if not period_start:
        today = date.today()
        period_start = date(today.year, today.month, 1)
    
    if not period_end:
        period_end = date.today()
    
    leaderboard = TechnicianService.get_leaderboard(db, period_start, period_end, limit)
    return leaderboard

@router.post("/satisfaction", response_model=CustomerSatisfactionSchema, status_code=status.HTTP_201_CREATED)
async def record_customer_satisfaction(
    satisfaction: CustomerSatisfactionCreate,
    db: Session = Depends(get_db)
):
    """Record customer satisfaction rating (public endpoint for customer feedback)"""
    try:
        csat = TechnicianService.record_satisfaction(
            db,
            satisfaction.task_id,
            satisfaction.rating,
            satisfaction.feedback
        )
        return csat
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/{technician_id}/altitude")
async def get_technician_altitude(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get technician's current altitude level and permissions"""
    # Get latest KPI
    from app.models.finance_extended import TechnicianKPI
    latest_kpi = db.query(TechnicianKPI).filter(
        TechnicianKPI.technician_id == technician_id
    ).order_by(TechnicianKPI.created_at.desc()).first()
    
    if not latest_kpi:
        return {
            "technician_id": technician_id,
            "altitude_level": 1,
            "score": 0,
            "description": "No performance data yet"
        }
    
    altitude_descriptions = {
        1: "Probationary - Limited permissions, closely monitored",
        2: "Reliable Technician - Standard permissions",
        3: "Experienced - Can handle priority projects",
        4: "Lead Technician - Can assign tasks, auto-approval for small variances",
        5: "Expert - Full permissions, trusted with strategic projects"
    }
    
    return {
        "technician_id": technician_id,
        "altitude_level": latest_kpi.altitude_level,
        "score": float(latest_kpi.total_score),
        "description": altitude_descriptions.get(latest_kpi.altitude_level),
        "completion_rate": float(latest_kpi.completion_rate),
        "on_time_rate": float(latest_kpi.on_time_rate),
        "csat_score": float(latest_kpi.csat_score) if latest_kpi.csat_score else None
    }

@router.get("/satisfaction", response_model=List[CustomerSatisfactionSchema])
async def list_customer_satisfaction(
    technician_id: int = Query(None),
    task_id: int = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List customer satisfaction feedback records"""
    return TechnicianService.get_satisfaction_records(db, technician_id, task_id, limit) 