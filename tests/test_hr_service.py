# ======================================================================
# FILE: tests/test_hr_service.py
# ======================================================================
import pytest
from datetime import date, datetime
from decimal import Decimal
from app.services.hr_service import HRService
from app.models import hr as models
from app.models.hr import PaymentStatus, ComplaintSeverity
from app.schemas.hr import (
    EmployeeProfileCreate,
    RateCardCreate,
    AttendanceRecordCreate,
    ComplaintCreate,
)


@pytest.fixture
def db_session(session):
    """Fixture that yields a database session for service tests."""
    yield session


def test_create_employee_profile(db_session):
    data = EmployeeProfileCreate(
        user_id=1,
        employee_code="EMP001",
        engagement_type="full_time",
        hire_date=date.today(),
        department="IT",
        designation="Technician",
        emergency_contact_name="John Doe",
        emergency_contact_phone="0712345678",
        address="Nairobi",
        bank_name="KCB",
        bank_account="123456789",
        certification_level="Advanced"
    )
    profile = HRService.create_employee_profile(db_session, data)
    assert profile.id is not None
    assert profile.employee_code == "EMP001"


def test_create_rate_card(db_session):
    data = RateCardCreate(
        employee_id=1,
        engagement_type="full_time",
        base_rate=Decimal("5000.00"),
        rate_unit="month",
        valid_from=date.today(),
        valid_to=None,
        skill_multiplier=Decimal("1.2"),
        certification_bonus=Decimal("200.00"),
        overtime_rate=Decimal("50.00"),
        tax_rate=Decimal("10.00"),
        insurance_deduction=Decimal("100.00"),
        notes="Standard rate card"
    )
    rate_card = HRService.create_rate_card(db_session, data)
    assert rate_card.id is not None
    assert rate_card.base_rate == Decimal("5000.00")


def test_record_attendance(db_session):
    data = AttendanceRecordCreate(
        employee_id=1,
        date=date.today(),
        status="present",
        check_in=datetime.now(),
        check_out=datetime.now(),
        check_in_location="HQ",
        check_out_location="HQ"
    )
    attendance = HRService.record_attendance(db_session, data)
    assert attendance.id is not None
    assert attendance.status == "present"


def test_record_and_investigate_complaint(db_session):
    complaint_data = ComplaintCreate(
        employee_id=1,
        complaint_type="performance",
        description="Customer reported delay",
        severity=ComplaintSeverity.MEDIUM,
        task_id=None,
        customer_name="Alice",
        customer_phone="0712000111"
    )
    complaint = HRService.record_complaint(db_session, complaint_data)
    assert complaint.id is not None
    assert complaint.description == "Customer reported delay"

    # Investigate complaint
    result = HRService.investigate_complaint(
        db_session,
        complaint_id=complaint.id,
        valid=True,
        notes="Confirmed delay",
        investigator_id=99
    )
    assert result.is_valid is True
    assert result.resolution == "Valid"


def test_calculate_and_approve_payout(db_session):
    payout = HRService.calculate_payout(
        db=db_session,
        employee_id=1,
        period_start=date(2025, 10, 1),
        period_end=date(2025, 10, 31),
    )
    assert payout.id is not None
    assert payout.status == PaymentStatus.PENDING

    approved = HRService.approve_payout(
        db=db_session,
        payout_id=payout.id,
        approved=True,
        notes="All good",
        approver_id=2
    )
    assert approved.status == PaymentStatus.APPROVED


def test_mark_payout_paid(db_session):
    payout = HRService.calculate_payout(
        db_session, 1, date(2025, 10, 1), date(2025, 10, 31)
    )
    HRService.approve_payout(db_session, payout.id, True, "ok", 1)
    paid = HRService.mark_payout_paid(db_session, payout.id, "mpesa", "TXN123")
    assert paid.status == PaymentStatus.PAID
    assert paid.payment_reference == "TXN123"
