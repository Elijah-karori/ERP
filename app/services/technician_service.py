from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import List, Optional
from app.models.finance import TechnicianKPI, CustomerSatisfaction, BOMVariance
from app.models.project import Task, TaskStatus
import logging
from app.services.workflow_service import WorkflowService

logger = logging.getLogger(__name__)

class TechnicianService:
    """Service for technician performance tracking"""
    
    ALTITUDE_THRESHOLDS = {
        1: (0, 60),    # Probationary
        2: (60, 75),   # Reliable
        3: (75, 85),   # Experienced
        4: (85, 95),   # Lead
        5: (95, 100)   # Expert
    }
    
    @staticmethod
    def calculate_kpis(db: Session, technician_id: int, period_start: date, period_end: date) -> TechnicianKPI:
        """Calculate comprehensive KPIs for a technician"""
        
        # Get or create KPI record
        kpi = db.query(TechnicianKPI).filter(
            and_(
                TechnicianKPI.technician_id == technician_id,
                TechnicianKPI.period_start == period_start,
                TechnicianKPI.period_end == period_end
            )
        ).first()
        
        if not kpi:
            kpi = TechnicianKPI(
                technician_id=technician_id,
                period_start=period_start,
                period_end=period_end
            )
            db.add(kpi)
        
        # Get all tasks in period
        tasks = db.query(Task).filter(
            and_(
                Task.technician_id == technician_id,
                Task.created_at >= period_start,
                Task.created_at <= period_end
            )
        ).all()
        
        kpi.tasks_assigned = len(tasks)
        
        # Completed tasks
        completed_tasks = [t for t in tasks if t.status == TaskStatus.COMPLETED]
        kpi.tasks_completed = len(completed_tasks)
        
        # On-time tasks
        on_time = [t for t in completed_tasks if t.completed_at and t.scheduled_date and t.completed_at <= t.scheduled_date]
        kpi.tasks_on_time = len(on_time)
        
        # First-time fixes (no revisits - simplified: tasks completed without being reopened)
        kpi.first_time_fixes = len(completed_tasks)  # Would need revisit tracking for accuracy
        
        # Calculate rates
        kpi.completion_rate = (Decimal(kpi.tasks_completed) / Decimal(kpi.tasks_assigned) * 100) if kpi.tasks_assigned > 0 else Decimal('0')
        kpi.on_time_rate = (Decimal(kpi.tasks_on_time) / Decimal(kpi.tasks_completed) * 100) if kpi.tasks_completed > 0 else Decimal('0')
        kpi.ftfr = (Decimal(kpi.first_time_fixes) / Decimal(kpi.tasks_completed) * 100) if kpi.tasks_completed > 0 else Decimal('0')
        
        # Average variance percentage
        task_ids = [t.id for t in tasks]
        if task_ids:
            avg_variance = db.query(func.avg(BOMVariance.variance_percent)).filter(
                BOMVariance.task_id.in_(task_ids)
            ).scalar()
            kpi.avg_variance_pct = Decimal(str(avg_variance)) if avg_variance else Decimal('0')
        
        # CSAT score
        csat_records = db.query(CustomerSatisfaction).filter(
            and_(
                CustomerSatisfaction.technician_id == technician_id,
                CustomerSatisfaction.created_at >= period_start,
                CustomerSatisfaction.created_at <= period_end
            )
        ).all()
        
        if csat_records:
            avg_rating = sum(c.rating for c in csat_records) / len(csat_records)
            kpi.csat_score = Decimal(str(avg_rating / 5 * 100))  # Convert to percentage
        
        # Calculate total score (weighted)
        kpi.total_score = (
            kpi.completion_rate * Decimal('0.3') +
            kpi.on_time_rate * Decimal('0.2') +
            kpi.ftfr * Decimal('0.2') +
            (100 - abs(kpi.avg_variance_pct)) * Decimal('0.1') +  # Penalize variance
            (kpi.csat_score or Decimal('70')) * Decimal('0.2')  # Default to 70 if no CSAT
        )
        
        # Determine altitude level
        for level, (min_score, max_score) in TechnicianService.ALTITUDE_THRESHOLDS.items():
            if min_score <= kpi.total_score <= max_score:
                kpi.altitude_level = level
                break
        
        db.commit()
        db.refresh(kpi)
        
        return kpi
    
    @staticmethod
    def get_leaderboard(db: Session, period_start: date, period_end: date, limit: int = 10) -> List[TechnicianKPI]:
        """Get top performing technicians"""
        return db.query(TechnicianKPI).filter(
            and_(
                TechnicianKPI.period_start == period_start,
                TechnicianKPI.period_end == period_end
            )
        ).order_by(TechnicianKPI.total_score.desc()).limit(limit).all()
    
    @staticmethod
    def record_satisfaction(db: Session, task_id: int, rating: int, feedback: Optional[str] = None) -> CustomerSatisfaction:
        """Record customer satisfaction rating"""
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError("Task not found")
        
        csat = CustomerSatisfaction(
            task_id=task_id,
            technician_id=task.technician_id,
            rating=rating,
            feedback=feedback
        )
        db.add(csat)
        db.commit()
        db.refresh(csat)
        
        return csat
        
@staticmethod
def approve_task_completion(db: Session, task_id: int, approver_id: int, approve: bool, comment: str = None):
        """Approve or reject technician task completion"""
        from app.models.project import Task, TaskStatus
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError("Task not found")

        wf = WorkflowService(db)
        if approve:
            wf.start_workflow(
                entity_type="task_completion",
                entity_id=task.id,
                initiator_id=approver_id,
                action="approve",
                comment=comment
            )
            task.status = TaskStatus.APPROVED
        else:
            wf.start_workflow(
                entity_type="task_completion",
                entity_id=task.id,
                initiator_id=approver_id,
                action="reject",
                comment=comment
            )
            task.status = TaskStatus.REJECTED

@staticmethod
def get_satisfaction_records(
    db: Session,
    technician_id: Optional[int] = None,
    task_id: Optional[int] = None,
    limit: int = 50
) -> List[CustomerSatisfaction]:
    """Fetch customer satisfaction records with filters"""
    query = db.query(CustomerSatisfaction)
    if technician_id:
        query = query.filter(CustomerSatisfaction.technician_id == technician_id)
    if task_id:
        query = query.filter(CustomerSatisfaction.task_id == task_id)
    return query.order_by(CustomerSatisfaction.created_at.desc()).limit(limit).all()
