# ============================================================================
# FILE: app/services/hr_service.py
# ============================================================================
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Optional
import logging
from app.core.security import get_password_hash
from app.services.workflow_service import WorkflowService
from app.schemas.workflow import WorkflowInstanceCreate
from app.models.workflow import WorkflowStatus, WorkflowDefinition

from app.models.hr import (
    EmployeeProfile, RateCard, Payout, Complaint, AttendanceRecord,
    EngagementType, PaymentStatus, ComplaintSeverity, OrganizationUnit,
    LeaveType, LeaveAllocation, LeaveRequest, OrgUnitType
)
from app.models.project import Task, TaskStatus
from app.models.user import User

logger = logging.getLogger(__name__)

def safe_decimal(value):
    return value if value is not None else Decimal('0')

class HRService:
    """HR and Payroll Service"""

    # Adjustment thresholds
    ATTENDANCE_PENALTY_THRESHOLD = 80.0  # Below 80% attendance
    QUALITY_BONUS_THRESHOLD = 4.5        # Above 4.5 rating
    ON_TIME_BONUS_THRESHOLD = 90.0       # Above 90% on-time completion



    @staticmethod
    def ensure_user_exists(db: Session, email: str, full_name: str, phone: Optional[str] = None) -> User:
        """Ensure a user exists before creating employee profile."""
        user = db.query(User).filter(User.email == email).first()
        if user:
            return user

        hashed_password = get_password_hash("TempPass@123")
        user = User(
            email=email,
            full_name=full_name,
            phone=phone,
            hashed_password=hashed_password,
            is_employee=True,
            employee_status="employee",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def toggle_employee_status(db: Session, user_id: int) -> dict:
        """Toggle a user's employee status."""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        user.is_employee = not user.is_employee
        user.employee_status = "employee" if user.is_employee else "non_employee"
        db.commit()
        db.refresh(user)
        return {"detail": f"User '{user.full_name}' is now {user.employee_status}"}


    @staticmethod
    def create_employee_profile(
        db: Session,
        user_id: int,
        employee_code: str,
        engagement_type: EngagementType,
        hire_date: date,
        initiated_by: Optional[int] = None,   # <--- new param
        **kwargs
    ) -> EmployeeProfile:
        """Create employee profile with workflow trigger"""

        from app.models.user import User
        from app.services.workflow_service import WorkflowService

        # Check user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Prevent duplicate profiles
        if db.query(EmployeeProfile).filter_by(user_id=user_id).first():
            raise ValueError(f"Employee profile already exists for user {user_id}")

        # Create profile (status inactive until approved)
        profile = EmployeeProfile(
            user_id=user_id,
            employee_code=employee_code,
            engagement_type=engagement_type,
            hire_date=hire_date,
            is_active=False,  # <-- starts inactive
            **kwargs
        )
        db.add(profile)
        db.flush()  # get profile.id

        # Trigger onboarding workflow
        onboarding_workflow = db.query(WorkflowDefinition).filter_by(model_name="EmployeeProfile").first()
        if onboarding_workflow:
            instance_data = WorkflowInstanceCreate(
                workflow_id=onboarding_workflow.id,
                related_model="EmployeeProfile",
                related_id=profile.id,
                initiated_by=initiated_by or user_id
            )
            WorkflowService.start_workflow_instance(db=db, data=instance_data)
            logger.info(f"Workflow started for employee profile {profile.id}")

        db.commit()
        db.refresh(profile)
        return profile

    @staticmethod
    def create_rate_card(
        db: Session,
        employee_id: int,
        engagement_type: EngagementType,
        base_rate: Decimal,
        rate_unit: str,
        valid_from: date,
        **kwargs
    ) -> RateCard:
        """Create rate card for employee"""

        # Deactivate previous rate cards
        db.query(RateCard).filter(
            RateCard.employee_id == employee_id,
            RateCard.is_active == True
        ).update({"is_active": False})

        rate_card = RateCard(
            employee_id=employee_id,
            engagement_type=engagement_type,
            base_rate=base_rate,
            rate_unit=rate_unit,
            valid_from=valid_from,
            **kwargs
        )

        db.add(rate_card)
        db.commit()
        db.refresh(rate_card)

        logger.info(f"✓ Created rate card for employee {employee_id}: {base_rate} {rate_unit}")
        return rate_card

    @staticmethod
    def calculate_payout(
        db: Session,
        employee_id: int,
        period_start: date,
        period_end: date,
        task_id: Optional[int] = None

    ) -> Payout:
        """
        Calculate payout with all adjustments.

        Calculation steps:
        1. Get base rate from rate card
        2. Calculate based on engagement type
        3. Apply attendance adjustment
        4. Apply quality bonus
        5. Apply complaint deduction
        6. Apply on-time bonus
        7. Apply certification bonus
        8. Calculate tax and deductions
        9. Calculate gross and net
        """

        # Get employee profile
        profile = db.query(EmployeeProfile).filter(
            EmployeeProfile.id == employee_id
        ).first()

        if not profile:
            raise ValueError(f"Employee profile not found for user {employee_id}")

        # Get active rate card
        rate_card = db.query(RateCard).filter(
            and_(
                RateCard.employee_id == employee_id,
                RateCard.is_active == True,
                RateCard.valid_from <= period_end
            )
        ).order_by(RateCard.valid_from.desc()).first()

        if not rate_card:
            raise ValueError(f"No active rate card found for employee {employee_id}")

        # Initialize payout
        payout = Payout(
            employee_id=employee_id,
            period_start=period_start,
            period_end=period_end,
            base_amount=Decimal('0'),
            gross_amount=Decimal('0'),
            net_amount=Decimal('0')
        )

        # STEP 1: Calculate base amount based on engagement type
        if profile.engagement_type == EngagementType.FULL_TIME:
            # Monthly salary
            payout.base_amount = rate_card.base_rate

        elif profile.engagement_type == EngagementType.TASK_BASED:
            # Count completed tasks in period
            if task_id:
                # Single task payout
                task = db.query(Task).filter(Task.id == task_id).first()
                if task and task.status == TaskStatus.COMPLETED:
                    payout.tasks_completed = 1
            else:
                # All tasks in period
                tasks = db.query(Task).filter(
                    and_(
                        Task.technician_id == employee_id,
                        Task.status == TaskStatus.COMPLETED,
                        Task.completed_at >= period_start,
                        Task.completed_at <= period_end
                    )
                ).all()
                payout.tasks_completed = len(tasks)

            # Base = rate * tasks * skill multiplier
            payout.base_amount = (
                rate_card.base_rate *
                payout.tasks_completed *
                rate_card.skill_multiplier
            )

        elif profile.engagement_type == EngagementType.SERVICE_BASED:
            # Similar to task-based but with service requests
            payout.tasks_completed = db.query(Task).filter(
                and_(
                    Task.technician_id == employee_id,
                    Task.status == TaskStatus.COMPLETED,
                    Task.completed_at >= period_start,
                    Task.completed_at <= period_end
                )
            ).count()

            payout.base_amount = (
                rate_card.base_rate *
                payout.tasks_completed *
                rate_card.skill_multiplier
            )

        elif profile.engagement_type == EngagementType.CONTRACT:
            # Project-based or fixed term
            payout.base_amount = rate_card.base_rate

        elif profile.engagement_type == EngagementType.HYBRID:
            # Base salary + task bonuses
            base_salary = rate_card.base_rate

            tasks = db.query(Task).filter(
                and_(
                    Task.technician_id == employee_id,
                    Task.status == TaskStatus.COMPLETED,
                    Task.completed_at >= period_start,
                    Task.completed_at <= period_end
                )
            ).all()

            payout.tasks_completed = len(tasks)
            task_bonus = payout.tasks_completed * 500  # KSh 500 per task

            payout.base_amount = base_salary + Decimal(task_bonus)

        # STEP 2: Calculate attendance adjustment
        attendance_rate = HRService._calculate_attendance_rate(
            db, employee_id, period_start, period_end
        )
        profile.attendance_rate = attendance_rate

        if attendance_rate < HRService.ATTENDANCE_PENALTY_THRESHOLD:
            # Penalty: -10% for every 10% below threshold
            penalty_pct = (HRService.ATTENDANCE_PENALTY_THRESHOLD - attendance_rate) / 10
            payout.attendance_adjustment = -(payout.base_amount * Decimal(penalty_pct) / 100)
            logger.info(f"Attendance penalty: {payout.attendance_adjustment} (rate: {attendance_rate}%)")

        # STEP 3: Quality bonus
        if profile.quality_rating >= HRService.QUALITY_BONUS_THRESHOLD:
            # Bonus: +15% for high quality
            payout.quality_bonus = payout.base_amount * Decimal('0.15')
            logger.info(f"Quality bonus: {payout.quality_bonus} (rating: {profile.quality_rating})")

        # STEP 4: Complaint deduction
        complaints = db.query(Complaint).filter(
            and_(
                Complaint.employee_id == employee_id,
                Complaint.is_valid == True,
                Complaint.reported_at >= period_start,
                Complaint.reported_at <= period_end,
                Complaint.applied_to_payout_id == None  # Not yet applied
            )
        ).all()

        total_complaint_deduction = Decimal('0')
        for complaint in complaints:
            if complaint.severity == ComplaintSeverity.LOW:
                deduction = payout.base_amount * Decimal('0.02')  # 2%
            elif complaint.severity == ComplaintSeverity.MEDIUM:
                deduction = payout.base_amount * Decimal('0.05')  # 5%
            elif complaint.severity == ComplaintSeverity.HIGH:
                deduction = payout.base_amount * Decimal('0.10')  # 10%
            else:  # CRITICAL
                deduction = payout.base_amount * Decimal('0.20')  # 20%

            total_complaint_deduction += deduction
            complaint.deduction_amount = deduction

        payout.complaint_deduction = total_complaint_deduction
        profile.complaint_count = len(complaints)

        # STEP 5: On-time bonus
        on_time_rate = HRService._calculate_on_time_rate(
            db, employee_id, period_start, period_end
        )

        if on_time_rate >= HRService.ON_TIME_BONUS_THRESHOLD:
            # Bonus: +5% for high on-time rate
            payout.on_time_bonus = payout.base_amount * Decimal('0.05')
            logger.info(f"On-time bonus: {payout.on_time_bonus} (rate: {on_time_rate}%)")

        # STEP 6: Certification bonus
        if profile.certification_level:
            payout.certification_bonus = rate_card.certification_bonus

        # STEP 7: Calculate gross amount
        payout.gross_amount = (
            safe_decimal(payout.base_amount) +
            safe_decimal(payout.attendance_adjustment) +
            safe_decimal(payout.quality_bonus) +
            safe_decimal(payout.on_time_bonus) +
            safe_decimal(payout.certification_bonus) +
            safe_decimal(payout.overtime_pay) +
            safe_decimal(payout.other_adjustments) -
            safe_decimal(payout.complaint_deduction)
        )

        # STEP 8: Calculate deductions
        payout.tax_deduction = payout.gross_amount * (rate_card.tax_rate / 100)
        payout.complaint_deduction = rate_card.insurance_deduction

        # STEP 9: Calculate net amount
        payout.net_amount = (
            payout.gross_amount -
            payout.tax_deduction -
            payout.complaint_deduction
        )

        # Save payout
        db.add(payout)
        db.flush()

        # Link complaints to this payout
        for complaint in complaints:
            complaint.applied_to_payout_id = payout.id

        db.commit()
        db.refresh(payout)

        logger.info(f"✓ Payout calculated: Employee {employee_id}, Net: KSh {payout.net_amount}")
        return payout

    @staticmethod
    def _calculate_attendance_rate(
        db: Session,
        employee_id: int,
        period_start: date,
        period_end: date
    ) -> float:
        """Calculate attendance rate for period"""

        # Count working days (exclude weekends)
        total_days = (period_end - period_start).days + 1
        working_days = 0
        current = period_start

        while current <= period_end:
            if current.weekday() < 5:  # Monday = 0, Friday = 4
                working_days += 1
            current += timedelta(days=1)

        if working_days == 0:
            return 100.0

        # Count present days
        present_days = db.query(AttendanceRecord).filter(
            and_(
                AttendanceRecord.employee_id == employee_id,
                AttendanceRecord.date >= period_start,
                AttendanceRecord.date <= period_end,
                AttendanceRecord.status.in_(['present', 'half_day'])
            )
        ).count()

        # Count half days as 0.5
        half_days = db.query(AttendanceRecord).filter(
            and_(
                AttendanceRecord.employee_id == employee_id,
                AttendanceRecord.date >= period_start,
                AttendanceRecord.date <= period_end,
                AttendanceRecord.status == 'half_day'
            )
        ).count()

        effective_present = present_days - (half_days * 0.5)
        attendance_rate = (effective_present / working_days) * 100

        return round(attendance_rate, 2)

    @staticmethod
    def _calculate_on_time_rate(
        db: Session,
        employee_id: int,
        period_start: date,
        period_end: date
    ) -> float:
        """Calculate on-time completion rate"""

        tasks = db.query(Task).filter(
            and_(
                Task.technician_id == employee_id,
                Task.status == TaskStatus.COMPLETED,
                Task.completed_at >= period_start,
                Task.completed_at <= period_end
            )
        ).all()

        if not tasks:
            return 100.0

        on_time_count = sum(
            1 for task in tasks
            if task.scheduled_date and task.completed_at and
            task.completed_at.date() <= task.scheduled_date
        )

        return (on_time_count / len(tasks)) * 100

    @staticmethod
    def approve_payout(
        db: Session,
        payout_id: int,
        approver_id: int
    ) -> Payout:
        """Approve payout for payment"""

        payout = db.query(Payout).filter(Payout.id == payout_id).first()
        if not payout:
            raise ValueError(f"Payout {payout_id} not found")

        if payout.status != PaymentStatus.PENDING:
            raise ValueError(f"Payout is not pending (current status: {payout.status})")

        payout.status = PaymentStatus.APPROVED
        payout.approved_by = approver_id
        payout.approved_at = datetime.utcnow()

        db.commit()
        db.refresh(payout)

        logger.info(f"✓ Payout {payout_id} approved by user {approver_id}")
        return payout

    @staticmethod
    def mark_payout_paid(
        db: Session,
        payout_id: int,
        payment_method: str,
        payment_reference: str
    ) -> Payout:
        """Mark payout as paid"""

        payout = db.query(Payout).filter(Payout.id == payout_id).first()
        if not payout:
            raise ValueError(f"Payout {payout_id} not found")

        if payout.status != PaymentStatus.APPROVED:
            raise ValueError("Payout must be approved before payment")

        payout.status = PaymentStatus.PAID
        payout.paid_at = datetime.utcnow()
        payout.payment_method = payment_method
        payout.payment_reference = payment_reference

        db.commit()
        db.refresh(payout)

        logger.info(f"✓ Payout {payout_id} marked as paid: {payment_method} - {payment_reference}")
        return payout

    @staticmethod
    def record_complaint(
        db: Session,
        employee_id: int,
        complaint_type: str,
        description: str,
        severity: ComplaintSeverity = ComplaintSeverity.MEDIUM,
        task_id: Optional[int] = None,
        customer_name: Optional[str] = None,
        customer_phone: Optional[str] = None
    ) -> Complaint:
        """Record customer complaint"""

        complaint = Complaint(
            employee_id=employee_id,
            task_id=task_id,
            complaint_type=complaint_type,
            severity=severity,
            description=description,
            customer_name=customer_name,
            customer_phone=customer_phone
        )

        db.add(complaint)
        db.commit()
        db.refresh(complaint)

        logger.info(f"✓ Complaint recorded against employee {employee_id}: {complaint_type}")
        return complaint

    @staticmethod
    def investigate_complaint(
        db: Session,
        complaint_id: int,
        investigator_id: int,
        is_valid: bool,
        investigation_notes: str,
        resolution: Optional[str] = None
    ) -> Complaint:
        """Investigate and resolve complaint"""

        complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found")

        complaint.is_valid = is_valid
        complaint.investigated_by = investigator_id
        complaint.investigation_notes = investigation_notes
        complaint.resolution = resolution
        complaint.resolved_at = datetime.utcnow()

        db.commit()
        db.refresh(complaint)

        logger.info(f"✓ Complaint {complaint_id} investigated: valid={is_valid}")
        return complaint

    @staticmethod
    def record_attendance(
        db: Session,
        employee_id: int,
        date: date,
        status: str,
        check_in: Optional[datetime] = None,
        check_out: Optional[datetime] = None,
        check_in_location: Optional[str] = None,
        check_out_location: Optional[str] = None
    ) -> AttendanceRecord:
        """Record daily attendance"""

        # Check if record already exists
        existing = db.query(AttendanceRecord).filter(
            and_(
                AttendanceRecord.employee_id == employee_id,
                AttendanceRecord.date == date
            )
        ).first()

        if existing:
            # Update existing record
            existing.status = status
            if check_in:
                existing.check_in = check_in
            if check_out:
                existing.check_out = check_out
            if check_in_location:
                existing.check_in_location = check_in_location
            if check_out_location:
                existing.check_out_location = check_out_location

            # Calculate hours worked
            if existing.check_in and existing.check_out:
                hours = (existing.check_out - existing.check_in).total_seconds() / 3600
                existing.hours_worked = Decimal(str(round(hours, 2)))

            db.commit()
            db.refresh(existing)
            return existing

        # Create new record
        record = AttendanceRecord(
            employee_id=employee_id,
            date=date,
            status=status,
            check_in=check_in,
            check_out=check_out,
            check_in_location=check_in_location,
            check_out_location=check_out_location
        )

        # Calculate hours worked
        if check_in and check_out:
            hours = (check_out - check_in).total_seconds() / 3600
            record.hours_worked = Decimal(str(round(hours, 2)))

        db.add(record)
        db.commit()
        db.refresh(record)

        logger.info(f"✓ Attendance recorded: Employee {employee_id}, Date {date}, Status {status}")
        return record

    @staticmethod
    def get_pending_payouts(db: Session, limit: int = 50) -> List[Payout]:
        """Get all pending payouts"""
        return db.query(Payout).filter(
            Payout.status == PaymentStatus.PENDING
        ).order_by(Payout.created_at.desc()).limit(limit).all()

    @staticmethod
    def get_employee_payouts(
        db: Session,
        employee_id: int,
        limit: int = 10
    ) -> List[Payout]:
        """Get payout history for employee"""
        return db.query(Payout).filter(
            Payout.employee_id == employee_id
        ).order_by(Payout.period_end.desc()).limit(limit).all()

    @staticmethod
    def get_pending_complaints(db: Session, limit: int = 50) -> List[Complaint]:
        """Get complaints pending investigation"""
        return db.query(Complaint).filter(
            Complaint.is_valid == None
        ).order_by(Complaint.reported_at.desc()).limit(limit).all()

    @staticmethod
    def approve_leave_with_workflow(db: Session, leave_id: int, approver_id: int, approve: bool, comment: str = None):
            """Approve or reject leave request via workflow"""
            from app.models.hr import LeaveRequest, PaymentStatus
            leave = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
            if not leave:
                raise ValueError("Leave request not found")

            wf = WorkflowService()
            if approve:
                wf.start_workflow(
                    entity_type="leave_request",
                    entity_id=leave.id,
                    initiator_id=approver_id,
                    action="approve",
                    comment=comment
                )
                leave.status = "approved" # Should match WorkflowStatus or similar
            else:
                wf.start_workflow(
                    entity_type="leave_request",
                    entity_id=leave.id,
                    initiator_id=approver_id,
                    action="reject",
                    comment=comment
                )
                leave.status = "rejected"

            db.commit()
            db.refresh(leave)

            return leave

    # ============================================================================
    # ORGANIZATION UNIT MANAGEMENT
    # ============================================================================
    @staticmethod
    def create_org_unit(db: Session, name: str, unit_type: OrgUnitType, parent_id: Optional[int] = None, manager_id: Optional[int] = None) -> OrganizationUnit:
        unit = OrganizationUnit(name=name, unit_type=unit_type, parent_id=parent_id, manager_id=manager_id)
        db.add(unit)
        db.commit()
        db.refresh(unit)
        return unit

    @staticmethod
    def get_org_units(db: Session) -> List[OrganizationUnit]:
        return db.query(OrganizationUnit).all()

    # ============================================================================
    # LEAVE MANAGEMENT
    # ============================================================================
    @staticmethod
    def create_leave_type(db: Session, name: str, description: Optional[str] = None, is_paid: bool = True, default_annual_allocation: int = 0, carryover_limit: int = 0) -> LeaveType:
        lt = LeaveType(name=name, description=description, is_paid=is_paid, default_annual_allocation=default_annual_allocation, carryover_limit=carryover_limit)
        db.add(lt)
        db.commit()
        db.refresh(lt)
        return lt

    @staticmethod
    def allocate_leave(db: Session, employee_id: int, leave_type_id: int, year: int, total_days: int) -> LeaveAllocation:
        alloc = db.query(LeaveAllocation).filter_by(employee_id=employee_id, leave_type_id=leave_type_id, year=year).first()
        if alloc:
            alloc.total_days = total_days
        else:
            alloc = LeaveAllocation(employee_id=employee_id, leave_type_id=leave_type_id, year=year, total_days=total_days)
            db.add(alloc)
        db.commit()
        db.refresh(alloc)
        return alloc

    @staticmethod
    def calculate_accrual(emp: EmployeeProfile, lt: LeaveType, calculation_date: date = None) -> int:
        """Calculates leave accrual based on tenure and mid-year hiring proration."""
        if not calculation_date:
            calculation_date = date.today()

        # 1. Handle mid-year hires (proration)
        if emp.hire_date.year == calculation_date.year:
            # Months remaining in year
            months_worked = 12 - emp.hire_date.month + 1
            annual_base = (lt.default_annual_allocation / 12) * months_worked
        else:
            annual_base = lt.default_annual_allocation

        # 2. Tenure-based bonuses (Example: +1 day for every 2 years, capped at 5 extra days)
        tenure_years = (calculation_date - emp.hire_date).days // 365
        tenure_bonus = min(tenure_years // 2, 5)

        return int(annual_base + tenure_bonus)

    @staticmethod
    def request_leave(db: Session, employee_id: int, leave_type_id: int, start_date: date, end_date: date, reason: str, attachment_url: Optional[str] = None) -> LeaveRequest:
        # Calculate total days
        total_days = (end_date - start_date).days + 1
        if total_days <= 0:
            raise ValueError("Invalid leave dates")

        # Check balance
        year = start_date.year
        alloc = db.query(LeaveAllocation).filter_by(employee_id=employee_id, leave_type_id=leave_type_id, year=year).first()
        if not alloc:
            raise ValueError("No leave allocation found for this type/year")

        available = alloc.total_days - alloc.used_days - alloc.pending_days
        if available < total_days:
            raise ValueError(f"Insufficient leave balance. Available: {available}, Requested: {total_days}")

        # Check conflicts
        conflicts = db.query(LeaveRequest).filter(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status.in_(["pending", "approved", "manager_approved", "hr_approved"]),
            and_(
                LeaveRequest.start_date <= end_date,
                LeaveRequest.end_date >= start_date
            )
        ).first()
        if conflicts:
            raise ValueError("Leave request overlaps with an existing request")

        leave_req = LeaveRequest(
            employee_id=employee_id,
            leave_type_id=leave_type_id,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            reason=reason,
            attachment_url=attachment_url,
            status="pending"
        )
        db.add(leave_req)

        # Update pending days
        alloc.pending_days += total_days

        db.flush()

        # Trigger workflow
        HRService._initialize_leave_workflow(db, leave_req)

        db.commit()
        db.refresh(leave_req)
        return leave_req

    @staticmethod
    def _initialize_leave_workflow(db: Session, leave_req: LeaveRequest):
        """Initializes a multi-level approval workflow based on org structure."""
        from app.models.workflow import WorkflowDefinition, WorkflowStage, WorkflowInstance

        emp = db.query(EmployeeProfile).filter_by(id=leave_req.employee_id).first()
        if not emp:
            return

        # 1. Ensure a dynamic workflow definition for this request exists or use a generic one
        # For simplicity, we use/create a "Leave Approval" definition
        wf_def = db.query(WorkflowDefinition).filter_by(name=f"Leave Request {leave_req.id}").first()
        if not wf_def:
            wf_def = WorkflowDefinition(
                name=f"Leave Request {leave_req.id}",
                model_name="LeaveRequest"
            )
            db.add(wf_def)
            db.flush()

            # 2. Build stages based on hierarchy
            stages = []

            # Level 1: Immediate Manager
            if emp.manager_id:
                stages.append({"name": "Manager Approval", "required_role": "manager", "order": 1})

            # Level 2: Department Lead
            if emp.org_unit and emp.org_unit.unit_type == "department":
                if emp.org_unit.manager_id and emp.org_unit.manager_id != emp.manager_id:
                    stages.append({"name": "Department Lead Approval", "required_role": "dept_lead", "order": 2})
            elif emp.org_unit and emp.org_unit.parent and emp.org_unit.parent.unit_type == "department":
                dept = emp.org_unit.parent
                if dept.manager_id and dept.manager_id != emp.manager_id:
                    stages.append({"name": "Department Lead Approval", "required_role": "dept_lead", "order": 3})

            # Final Level: HR
            stages.append({"name": "HR Approval", "required_role": "hr", "order": 10})

            # Create the stages in DB
            prev_stage = None
            for i, s_data in enumerate(stages):
                stage = WorkflowStage(
                    workflow_id=wf_def.id,
                    name=s_data["name"],
                    order_index=i,
                    required_role=s_data["required_role"]
                )
                db.add(stage)
                db.flush()
                if prev_stage:
                    prev_stage.next_stage_id = stage.id
                prev_stage = stage

        # 3. Start the instance
        first_stage = db.query(WorkflowStage).filter_by(workflow_id=wf_def.id).order_by(WorkflowStage.order_index).first()
        instance = WorkflowInstance(
            workflow_id=wf_def.id,
            related_model="LeaveRequest",
            related_id=leave_req.id,
            current_stage_id=first_stage.id if first_stage else None,
            initiated_by=emp.user_id,
            status=WorkflowStatus.pending
        )
        db.add(instance)
