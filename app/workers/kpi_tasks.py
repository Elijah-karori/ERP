# ============================================================================
# FILE: app/workers/kpi_tasks.py
# ============================================================================
from celery import shared_task
from datetime import date, timedelta
from app.core.database import SessionLocal
from app.services.technician_service import TechnicianService
from app.models.user import User
import logging

logger = logging.getLogger(__name__)

@shared_task
def calculate_all_technician_kpis():
    """Calculate KPIs for all technicians - runs monthly"""
    db = SessionLocal()
    try:
        # Get current month period
        today = date.today()
        period_start = date(today.year, today.month, 1)
        period_end = today
        
        # Get all technicians
        technicians = db.query(User).join(User.roles).filter(
            User.is_active == True
        ).all()
        
        # Filter to only users with technician role
        tech_role_users = [u for u in technicians if any(r.name == 'technician' for r in u.roles)]
        
        results = []
        for tech in tech_role_users:
            try:
                kpi = TechnicianService.calculate_kpis(db, tech.id, period_start, period_end)
                results.append({
                    "technician_id": tech.id,
                    "name": tech.full_name,
                    "score": float(kpi.total_score),
                    "altitude": kpi.altitude_level
                })
                logger.info(f"✓ Calculated KPIs for {tech.full_name}: Score {kpi.total_score}")
            except Exception as e:
                logger.error(f"Failed to calculate KPIs for {tech.full_name}: {str(e)}")
        
        return {
            "status": "success",
            "technicians_processed": len(results),
            "results": results
        }
    
    finally:
        db.close()

@shared_task
def detect_all_pending_variances():
    """Scan all completed tasks and detect unprocessed variances"""
    db = SessionLocal()
    try:
        from app.models.project import Task, TaskStatus
        from app.services.finance_service import FinanceService
        
        # Get completed tasks without variance check
        tasks = db.query(Task).filter(
            Task.status == TaskStatus.COMPLETED,
            Task.has_variances == False
        ).all()
        
        total_variances = 0
        for task in tasks:
            variances = FinanceService.detect_variances(db, task.id)
            total_variances += len(variances)
        
        return {
            "status": "success",
            "tasks_scanned": len(tasks),
            "variances_detected": total_variances
        }
    
    finally:
        db.close()