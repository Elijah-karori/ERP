from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.hr import AttendanceRecord, Complaint, EngagementType, PaymentStatus, ComplaintSeverity
from app.services.hr_service import HRService
from app.services.workflow_service import WorkflowService
from app.schemas.hr import (
    EmployeeProfileCreate, EmployeeProfileResponse,
    RateCardCreate, RateCardResponse,
    PayoutCalculateRequest, PayoutResponse,
    ComplaintCreate, ComplaintResponse,
    AttendanceRecordCreate, AttendanceRecordResponse,
    PayoutApproveRequest,
    OrganizationUnitCreate, OrganizationUnitResponse,
    LeaveTypeCreate, LeaveTypeResponse,
    LeaveAllocationCreate, LeaveAllocationResponse,
    LeaveRequestCreate, LeaveRequestResponse
)
from app.models.hr import EmployeeProfile, LeaveRequest


router = APIRouter()


# ============================================================================
# Employee Profile Management
# ============================================================================

@router.post("/employees", response_model=EmployeeProfileResponse, status_code=status.HTTP_201_CREATED)
def create_employee_profile(
    data: EmployeeProfileCreate,
   db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create employee profile (Admin/HR only)"""
    try:
        profile = HRService.create_employee_profile(
            db=db,
            user_id=data.user_id,
            employee_code=data.employee_code,
          engagement_type=data.engagement_type,
            hire_date=data.hire_date,
            department=data.department,
            designation=data.designation,
            emergency_contact_name=data.emergency_contact_name,
            emergency_contact_phone=data.emergency_contact_phone,
            address=data.address,
            bank_name=data.bank_name,
            bank_account=data.bank_account,
            certification_level=data.certification_level,
            manager_id=data.manager_id,
            organization_unit_id=data.organization_unit_id
        )
        return profile
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/employees/{employee_id}", response_model=EmployeeProfileResponse)
def get_employee_profile(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get employee profile"""

    profile = db.query(EmployeeProfile).filter(
        EmployeeProfile.user_id == employee_id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Employee profile not found")

    return profile

@router.post("/workflow/{instance_id}/approve")
def approve_workflow_instance(
    instance_id: int,
    comment: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Approve or progress an active workflow instance."""
    from app.schemas.workflow import WorkflowActionCreate
    from app.models.workflow import WorkflowActionType

    try:
        action = WorkflowActionCreate(
            instance_id=instance_id,
            user_id=current_user.id,
            action=WorkflowActionType.approve,
            comment=comment
        )
        instance = WorkflowService.perform_workflow_action(db=db, data=action)
        return {"status": instance.status, "detail": f"Workflow {instance.id} moved to {instance.status}"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/employees/{user_id}/toggle-status")
def toggle_employee_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Activate/deactivate employee status."""
    try:
        result = HRService.toggle_employee_status(db, user_id)
        return {"status": "success", "message": result["detail"]}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/employees", response_model=List[EmployeeProfileResponse])
def list_employees(
    engagement_type: Optional[EngagementType] = None,
    is_active: bool = True,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all employees"""


    query = db.query(EmployeeProfile).filter(EmployeeProfile.is_active == is_active)

    if engagement_type:
        query = query.filter(EmployeeProfile.engagement_type == engagement_type)

    return query.offset(skip).limit(limit).all()


# ============================================================================
# Rate Card Management
# ============================================================================

@router.post("/rate-cards", response_model=RateCardResponse, status_code=status.HTTP_201_CREATED)
def create_rate_card(
    data: RateCardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create rate card for employee (Admin/HR only)"""
    try:
        rate_card = HRService.create_rate_card(
            db=db,
            employee_id=data.employee_id,
            engagement_type=data.engagement_type,
            base_rate=data.base_rate,
            rate_unit=data.rate_unit,
            valid_from=data.valid_from,
            skill_multiplier=data.skill_multiplier,
            certification_bonus=data.certification_bonus,
            overtime_rate=data.overtime_rate,
            tax_rate=data.tax_rate,
            insurance_deduction=data.insurance_deduction,
            valid_to=data.valid_to,
            notes=data.notes
        )
        return rate_card
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/rate-cards/{employee_id}", response_model=List[RateCardResponse])
def get_employee_rate_cards(
    employee_id: int,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get rate cards for employee"""
    from app.models.hr import RateCard

    query = db.query(RateCard).filter(RateCard.employee_id == employee_id)

    if active_only:
        query = query.filter(RateCard.is_active == True)

    return query.order_by(RateCard.valid_from.desc()).all()


# ============================================================================
# Payout Calculation & Management
# ============================================================================

@router.post("/payouts/calculate", response_model=PayoutResponse, status_code=status.HTTP_201_CREATED)
def calculate_payout(
    data: PayoutCalculateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Calculate payout for employee"""
    try:
        payout = HRService.calculate_payout(
            db=db,
            employee_id=data.employee_id,
            period_start=data.period_start,
            period_end=data.period_end,
            task_id=data.task_id,
            #user_id=current_user.id
        )
        return payout
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/payouts/pending", response_model=List[PayoutResponse])
def get_pending_payouts(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all pending payouts (Finance/Admin only)"""
    payouts = HRService.get_pending_payouts(db, limit)
    return payouts


@router.get("/payouts/employee/{employee_id}", response_model=List[PayoutResponse])
def get_employee_payouts(
    employee_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get payout history for employee"""
    payouts = HRService.get_employee_payouts(db, employee_id, limit)
    return payouts


@router.post("/payouts/{payout_id}/approve", response_model=PayoutResponse)
def approve_payout(
    payout_id: int,
    data: PayoutApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Approve payout (Finance/Admin only)"""
    try:
        if data.approved:
            payout = HRService.approve_payout(db, payout_id, current_user.id)
        else:
            # Reject payout
            from app.models.hr import Payout
            payout = db.query(Payout).filter(Payout.id == payout_id).first()
            if not payout:
                raise HTTPException(status_code=404, detail="Payout not found")
            payout.status = PaymentStatus.REJECTED
            payout.notes = data.notes
            db.commit()
            db.refresh(payout)

        return payout
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/payouts/{payout_id}/mark-paid", response_model=PayoutResponse)
def mark_payout_paid(
    payout_id: int,
    payment_method: str,
    payment_reference: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark payout as paid (Finance/Admin only)"""
    try:
        payout = HRService.mark_payout_paid(
            db=db,
            payout_id=payout_id,
            payment_method=payment_method,
            payment_reference=payment_reference
        )
        return payout
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# Complaint Management
# ============================================================================

@router.post("/complaints", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def record_complaint(
    data: ComplaintCreate,
    db: Session = Depends(get_db)
):
    """Record customer complaint (Public endpoint)"""
    complaint = HRService.record_complaint(
        db=db,
        employee_id=data.employee_id,
        complaint_type=data.complaint_type,
        description=data.description,
        severity=data.severity,
        task_id=data.task_id,
        customer_name=data.customer_name,
        customer_phone=data.customer_phone
    )
    return complaint


@router.get("/complaints/pending", response_model=List[ComplaintResponse])
def get_pending_complaints(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get complaints pending investigation"""
    complaints = HRService.get_pending_complaints(db, limit)
    return complaints


@router.post("/complaints/{complaint_id}/investigate", response_model=ComplaintResponse)
def investigate_complaint(
    complaint_id: int,
    is_valid: bool,
    investigation_notes: str,
    resolution: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Investigate and resolve complaint (HR/Admin only)"""
    try:
        complaint = HRService.investigate_complaint(
            db=db,
            complaint_id=complaint_id,
            investigator_id=current_user.id,
            is_valid=is_valid,
            investigation_notes=investigation_notes,
            resolution=resolution
        )
        return complaint
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# Attendance Management
# ============================================================================

@router.post("/attendance", response_model=AttendanceRecordResponse, status_code=status.HTTP_201_CREATED)
def record_attendance(
    data: AttendanceRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record daily attendance"""
    record = HRService.record_attendance(
        db=db,
        employee_id=data.employee_id,
        date=data.date,
        status=data.status,
        check_in=data.check_in,
        check_out=data.check_out,
       # check_in_location=data.check_in,
       # check_out_location=data.check_out
    )
    return record


@router.get("/attendance/{employee_id}", response_model=List[AttendanceRecordResponse])
def get_employee_attendance(
    employee_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get attendance records for employee"""
    from app.models.hr import AttendanceRecord
    from sqlalchemy import and_

    records = db.query(AttendanceRecord).filter(
        and_(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.date >= start_date,
            AttendanceRecord.date <= end_date
        )
    ).order_by(AttendanceRecord.date.desc()).all()

    return records


# ============================================================================
# Organization Unit Management
# ============================================================================

@router.post("/org-units", response_model=OrganizationUnitResponse, status_code=status.HTTP_201_CREATED)
def create_org_unit(
    data: OrganizationUnitCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create organization unit"""
    return HRService.create_org_unit(db, **data.model_dump())

@router.get("/org-units", response_model=List[OrganizationUnitResponse])
def list_org_units(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all organization units"""
    return HRService.get_org_units(db)


# ============================================================================
# Leave Management
# ============================================================================

@router.post("/leave-types", response_model=LeaveTypeResponse, status_code=status.HTTP_201_CREATED)
def create_leave_type(
    data: LeaveTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create leave type"""
    return HRService.create_leave_type(db, **data.model_dump())

@router.post("/leave-allocations", response_model=LeaveAllocationResponse, status_code=status.HTTP_201_CREATED)
def allocate_leave(
    data: LeaveAllocationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Allocate leave to employee"""
    return HRService.allocate_leave(
        db,
        employee_id=data.employee_id,
        leave_type_id=data.leave_type_id,
        year=data.year,
        total_days=data.total_days
    )

@router.post("/leave-requests", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
def request_leave(
    data: LeaveRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Submit a leave request"""
    try:
        return HRService.request_leave(
            db,
            employee_id=data.employee_id,
            leave_type_id=data.leave_type_id,
            start_date=data.start_date,
            end_date=data.end_date,
            reason=data.reason,
            attachment_url=data.attachment_url
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/leave-requests", response_model=List[LeaveRequestResponse])
def list_leave_requests(
    employee_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List leave requests"""
    query = db.query(LeaveRequest)
    if employee_id:
        query = query.filter(LeaveRequest.employee_id == employee_id)
    return query.all()


# ============================================================================
# Statistics & Reports
# ============================================================================

@router.get("/reports/payroll-summary")
def get_payroll_summary(
    period_start: date,
    period_end: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get payroll summary for period"""
    from app.models.hr import Payout
    from sqlalchemy import func, and_

    summary = db.query(
        func.count(Payout.id).label('total_payouts'),
        func.sum(Payout.gross_amount).label('total_gross'),
        func.sum(Payout.net_amount).label('total_net'),
        func.sum(Payout.tax_deduction).label('total_tax'),
        Payout.status
    ).filter(
        and_(
            Payout.period_start >= period_start,
            Payout.period_end <= period_end
        )
    ).group_by(Payout.status).all()

    return [
        {
            "status": row.status,
            "count": row.total_payouts,
            "gross_amount": float(row.total_gross or 0),
            "net_amount": float(row.total_net or 0),
            "tax_deduction": float(row.total_tax or 0)
        }
        for row in summary
    ]


@router.get("/reports/employee-performance/{employee_id}")
def get_employee_performance_report(
    employee_id: int,
    period_start: date,
    period_end: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get comprehensive performance report for employee"""
    from app.models.hr import EmployeeProfile, Payout, Complaint, AttendanceRecord
    from app.models.project import Task, TaskStatus
    from sqlalchemy import and_, func

    # Get employee profile
    profile = db.query(EmployeeProfile).filter(
        EmployeeProfile.user_id == employee_id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Tasks completed
    tasks_completed = db.query(func.count(Task.id)).filter(
        and_(
            Task.technician_id == employee_id,
            Task.status == TaskStatus.COMPLETED,
            Task.completed_at >= period_start,
            Task.completed_at <= period_end
        )
    ).scalar()

    # On-time completion rate
    on_time_rate = HRService._calculate_on_time_rate(db, employee_id, period_start, period_end)

    # Attendance rate
    attendance_rate = HRService._calculate_attendance_rate(db, employee_id, period_start, period_end)

    # Complaints
    complaints = db.query(Complaint).filter(
        and_(
            Complaint.employee_id == employee_id,
            Complaint.reported_at >= period_start,
            Complaint.reported_at <= period_end
        )
    ).all()

    valid_complaints = [c for c in complaints if c.is_valid]

    # Payouts
    payouts = db.query(Payout).filter(
        and_(
            Payout.employee_id == employee_id,
            Payout.period_start >= period_start,
            Payout.period_end <= period_end
        )
    ).all()

    total_earned = sum(p.net_amount for p in payouts if p.status == PaymentStatus.PAID)

    return {
        "employee_id": employee_id,
        "employee_code": profile.employee_code,
        "full_name": profile.user.full_name,
        "engagement_type": profile.engagement_type,
        "period_start": period_start,
        "period_end": period_end,
        "performance": {
            "tasks_completed": tasks_completed,
            "on_time_rate": round(on_time_rate, 2),
            "attendance_rate": round(attendance_rate, 2),
            "quality_rating": float(profile.quality_rating),
            "certification_level": profile.certification_level
        },
        "complaints": {
            "total": len(complaints),
            "valid": len(valid_complaints),
            "by_severity": {
                "low": len([c for c in valid_complaints if c.severity == ComplaintSeverity.LOW]),
                "medium": len([c for c in valid_complaints if c.severity == ComplaintSeverity.MEDIUM]),
                "high": len([c for c in valid_complaints if c.severity == ComplaintSeverity.HIGH]),
                "critical": len([c for c in valid_complaints if c.severity == ComplaintSeverity.CRITICAL])
            }
        },
        "financial": {
            "total_payouts": len(payouts),
            "total_earned": float(total_earned),
            "average_payout": float(total_earned / len(payouts)) if payouts else 0,
            "pending_payouts": len([p for p in payouts if p.status == PaymentStatus.PENDING])
        }
    }

@router.get("/attendance", response_model=List[AttendanceRecordResponse])
def list_attendance(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(AttendanceRecord)
    if employee_id:
        query = query.filter(AttendanceRecord.employee_id == employee_id)
    return query.all()


@router.get("/complaints", response_model=List[ComplaintResponse])
def list_complaints(employee_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Complaint)
    if employee_id:
        query = query.filter(Complaint.employee_id == employee_id)

    return query.all()
