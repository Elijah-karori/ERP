# ============================================================================
# FILE: app/models/hr.py (FINAL STRUCTURE)
# ============================================================================
from sqlalchemy import (
    Column, Integer, String, Enum, DateTime, Numeric, ForeignKey,
    Text, Boolean, Date, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


# -------------------- ENUMS --------------------
class EngagementType(str, enum.Enum):
    FULL_TIME = "FULL_TIME"
    CONTRACT = "CONTRACT"
    TASK_BASED = "TASK_BASED"
    SERVICE_BASED = "SERVICE_BASED"
    HYBRID = "HYBRID"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    PAID = "paid"
    REJECTED = "rejected"
    DISPUTED = "disputed"


class ComplaintSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class OrgUnitType(str, enum.Enum):
    COMPANY = "company"
    DIVISION = "division"
    DEPARTMENT = "department"
    TEAM = "team"


# -------------------- ORGANIZATION STRUCTURE --------------------
class OrganizationUnit(Base):
    """Represents a node in the org chart (Company, Division, Dept, Team)."""
    __tablename__ = "organization_units"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unit_type = Column(Enum(OrgUnitType), nullable=False)
    parent_id = Column(Integer, ForeignKey("organization_units.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    parent = relationship("OrganizationUnit", remote_side=[id], backref="children")
    manager = relationship("User", foreign_keys=[manager_id])
    employees = relationship("EmployeeProfile", back_populates="org_unit")


# -------------------- EMPLOYEE PROFILE --------------------
class EmployeeProfile(Base):
    """HR employee profile linked to a system user."""
    __tablename__ = "employee_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="SET NULL"), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    organization_unit_id = Column(Integer, ForeignKey("organization_units.id"), nullable=True)

    employee_code = Column(String, unique=True, nullable=False, index=True)
    engagement_type = Column(Enum(EngagementType), nullable=False)
    department = Column(String, nullable=True)
    designation = Column(String, nullable=True)
    hire_date = Column(Date, nullable=False)
    contract_end_date = Column(Date, nullable=True)
    termination_date = Column(Date, nullable=True)

    emergency_contact_name = Column(String, nullable=True)
    emergency_contact_phone = Column(String, nullable=True)
    address = Column(Text, nullable=True)

    attendance_rate = Column(Numeric(5, 2), default=100.0)
    quality_rating = Column(Numeric(3, 2), default=0.0)
    complaint_count = Column(Integer, default=0)
    certification_level = Column(String, nullable=True)

    bank_name = Column(String, nullable=True)
    bank_account = Column(String, nullable=True)
    tax_id = Column(String, nullable=True)

    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="employee_profile", uselist=False, foreign_keys=[user_id])
    role = relationship("Role", back_populates="employee_profile")
    manager = relationship("User", foreign_keys=[manager_id])
    org_unit = relationship("OrganizationUnit", back_populates="employees")

    rate_cards = relationship("RateCard", back_populates="employee", cascade="all, delete-orphan")
    payouts = relationship("Payout", back_populates="employee", cascade="all, delete-orphan")
    complaints = relationship("Complaint", back_populates="employee", cascade="all, delete-orphan")
    attendance_records = relationship("AttendanceRecord", back_populates="employee", cascade="all, delete-orphan")
    leave_requests = relationship("LeaveRequest", back_populates="employee", cascade="all, delete-orphan")
    leave_allocations = relationship("LeaveAllocation", back_populates="employee", cascade="all, delete-orphan")


# -------------------- RATE CARD --------------------
class RateCard(Base):
    __tablename__ = "rate_cards"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    engagement_type = Column(Enum(EngagementType), nullable=False)

    base_rate = Column(Numeric(10, 2), nullable=False)
    rate_unit = Column(String, nullable=False)
    skill_multiplier = Column(Numeric(3, 2), default=1.0)
    certification_bonus = Column(Numeric(10, 2), default=0)
    overtime_rate = Column(Numeric(10, 2), default=0)
    tax_rate = Column(Numeric(5, 2), default=0)
    insurance_deduction = Column(Numeric(10, 2), default=0)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    employee = relationship("EmployeeProfile", back_populates="rate_cards")


# -------------------- PAYOUT --------------------
class Payout(Base):
    __tablename__ = "payouts"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)

    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    base_amount = Column(Numeric(10, 2), nullable=False)
    tasks_completed = Column(Integer, default=0)
    hours_worked = Column(Numeric(10, 2), default=0)

    attendance_adjustment = Column(Numeric(10, 2), default=0)
    quality_bonus = Column(Numeric(10, 2), default=0)
    complaint_deduction = Column(Numeric(10, 2), default=0)
    on_time_bonus = Column(Numeric(10, 2), default=0)
    certification_bonus = Column(Numeric(10, 2), default=0)
    overtime_pay = Column(Numeric(10, 2), default=0)
    other_adjustments = Column(Numeric(10, 2), default=0)

    gross_amount = Column(Numeric(10, 2), nullable=False)
    net_amount = Column(Numeric(10, 2), nullable=False)

    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    employee = relationship("EmployeeProfile", back_populates="payouts")


# -------------------- COMPLAINT --------------------
class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)

    complaint_type = Column(String, nullable=False)
    severity = Column(Enum(ComplaintSeverity), default=ComplaintSeverity.MEDIUM)
    description = Column(Text, nullable=False)
    is_valid = Column(Boolean, nullable=True)
    deduction_amount = Column(Numeric(10, 2), default=0)
    reported_at = Column(DateTime(timezone=True), server_default=func.now())
    applied_to_payout_id = Column(Integer, ForeignKey("payouts.id"), nullable=True)

    employee = relationship("EmployeeProfile", back_populates="complaints")
    task = relationship("Task", backref="complaints")


# -------------------- ATTENDANCE --------------------
class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, nullable=False)
    hours_worked = Column(Numeric(5, 2), default=0)
    notes = Column(Text, nullable=True)
    check_in_location = Column(String, nullable=True)
    check_out_location = Column(String, nullable=True)

    employee = relationship("EmployeeProfile", back_populates="attendance_records")

    __table_args__ = (UniqueConstraint('employee_id', 'date', name='uix_employee_date'),)


# -------------------- LEAVE --------------------
class LeaveType(Base):
    __tablename__ = "leave_types"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    is_paid = Column(Boolean, default=True)
    default_annual_allocation = Column(Integer, default=0)
    carryover_limit = Column(Integer, default=0)


class LeaveAllocation(Base):
    __tablename__ = "leave_allocations"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)
    year = Column(Integer, nullable=False)
    total_days = Column(Integer, nullable=False)
    used_days = Column(Integer, default=0)
    pending_days = Column(Integer, default=0)

    employee = relationship("EmployeeProfile", back_populates="leave_allocations")
    leave_type = relationship("LeaveType")


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employee_profiles.id", ondelete="CASCADE"), nullable=False)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    total_days = Column(Integer, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, default="pending") # pending, manager_approved, hr_approved, rejected, cancelled
    attachment_url = Column(String, nullable=True)

    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)

    employee = relationship("EmployeeProfile", back_populates="leave_requests")
    leave_type = relationship("LeaveType")
