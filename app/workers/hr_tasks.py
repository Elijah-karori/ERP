# ============================================================================
# FILE: app/workers/hr_tasks.py
# ============================================================================
from celery import shared_task
from app.core.database import SessionLocal
from app.services.hr_service import HRService
from datetime import date
import logging

logger = logging.getLogger(__name__)

@shared_task
def run_leave_accrual():
    """Periodic task to update leave balances based on tenure/policies."""
    db = SessionLocal()
    try:
        # Example logic: Process all active employees
        from app.models.hr import EmployeeProfile, LeaveType, LeaveAllocation

        employees = db.query(EmployeeProfile).filter(EmployeeProfile.is_active == True).all()
        leave_types = db.query(LeaveType).all()

        current_year = date.today().year

        for emp in employees:
            for lt in leave_types:
                # Calculate accrual based on tenure/proration
                total_days = HRService.calculate_accrual(emp, lt)

                HRService.allocate_leave(
                    db,
                    employee_id=emp.id,
                    leave_type_id=lt.id,
                    year=current_year,
                    total_days=total_days
                )
        db.commit()
        logger.info("Successfully ran leave accrual task")
    except Exception as e:
        logger.error(f"Error running leave accrual: {str(e)}")
        db.rollback()
    finally:
        db.close()
