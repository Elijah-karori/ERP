from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from enum import Enum


# -------------------- ENUMS --------------------
class EngagementType(str, Enum):
    FULL_TIME = "FULL_TIME"
    CONTRACT = "CONTRACT"
    TASK_BASED = "TASK_BASED"
    SERVICE_BASED = "SERVICE_BASED"
    HYBRID = "HYBRID"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    PAID = "paid"
    REJECTED = "rejected"
    DISPUTED = "disputed"


class ComplaintSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# -------------------- EMPLOYEE PROFILE --------------------
class EmployeeProfileBase(BaseModel):
    user_id: int
    role_id: Optional[int] = None
    employee_code: str
    engagement_type: EngagementType
    department: Optional[str] = None
    designation: Optional[str] = None
    hire_date: date
    contract_end_date: Optional[date] = None
    termination_date: Optional[date] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    address: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account: Optional[str] = None
    tax_id: Optional[str] = None
    certification_level: Optional[str] = None
    notes: Optional[str] = None


class EmployeeProfileCreate(EmployeeProfileBase):
    pass



class EmployeeProfileResponse(EmployeeProfileBase):
    id: int
    is_active: bool
    quality_rating: Optional[Decimal] = None

    model_config = {
        "from_attributes": True  # ✅ v2
    }

class EmployeeProfileUpdate(BaseModel):
    department: Optional[str] = None
    designation: Optional[str] = None
    contract_end_date: Optional[date] = None
    termination_date: Optional[date] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class EmployeeProfile(EmployeeProfileBase):
    id: int
    attendance_rate: Optional[Decimal] = None
    quality_rating: Optional[Decimal] = None
    complaint_count: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True  # ✅ v2
    }

# -------------------- RATE CARD --------------------
class RateCardBase(BaseModel):
    employee_id: int
    engagement_type: EngagementType
    base_rate: Decimal
    rate_unit: str
    skill_multiplier: Optional[Decimal] = 1.0
    certification_bonus: Optional[Decimal] = 0
    overtime_rate: Optional[Decimal] = 0
    tax_rate: Optional[Decimal] = 0
    insurance_deduction: Optional[Decimal] = 0
    valid_from: date
    valid_to: Optional[date] = None
    is_active: bool = True
    notes: Optional[str] = None


class RateCardCreate(RateCardBase):
    pass
    model_config = {
        "from_attributes": True,   # v2 replacement for orm_mode
        "use_enum_values": True
    }

class RateCardResponse(RateCardBase):
    id: int
    is_active: bool # type: ignore

    model_config = {
        "from_attributes": True,
          "use_enum_values": True  # ✅ v2
    }

class RateCard(RateCardBase):
    id: int
    created_at: datetime

    model_config = {
        "from_attributes": True,  # ✅ v2
        "use_enum_values": True  # ✅ v2
    }

# -------------------- PAYOUT --------------------
class PayoutBase(BaseModel):
    employee_id: int
    period_start: date
    period_end: date
    base_amount: Decimal
    tasks_completed: Optional[int] = 0
    hours_worked: Optional[Decimal] = 0
    attendance_adjustment: Optional[Decimal] = 0
    quality_bonus: Optional[Decimal] = 0
    complaint_deduction: Optional[Decimal] = 0
    on_time_bonus: Optional[Decimal] = 0
    certification_bonus: Optional[Decimal] = 0
    overtime_pay: Optional[Decimal] = 0
    other_adjustments: Optional[Decimal] = 0
    gross_amount: Decimal
    net_amount: Decimal
    status: Optional[PaymentStatus] = PaymentStatus.PENDING
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    notes: Optional[str] = None

class PayoutApproveRequest(BaseModel):
    approved: bool = Field(..., description="True to approve, False to reject")
    notes: Optional[str] = None

class PayoutCreate(PayoutBase):
    pass

class PayoutResponse(BaseModel):
    id: int
    employee_id: int
    gross_amount: Decimal
    net_amount: Decimal
    status: PaymentStatus
    period_start: date
    period_end: date
    approved_by: Optional[int] = None
    payment_method: Optional[str] = None
    payment_reference: Optional[str] = None
    paid_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True  # ✅ v2
    }

class PayoutCalculateRequest(BaseModel):
    employee_id: int
    period_start: date
    period_end: date
    task_id: Optional[int] = None
    user_id: Optional[int] = None  # For auditing purposes


class Payout(PayoutBase):
    id: int
    created_at: datetime

    model_config = {
        "from_attributes": True  # ✅ v2
    }


# -------------------- COMPLAINT --------------------
class ComplaintBase(BaseModel):
    employee_id: int
    task_id: Optional[int] = None
    complaint_type: str
    severity: ComplaintSeverity = ComplaintSeverity.MEDIUM
    description: str
    is_valid: Optional[bool] = None
    deduction_amount: Optional[Decimal] = 0


class ComplaintCreate(ComplaintBase):
    pass

class ComplaintResponse(ComplaintBase):
    id: int
    is_valid: Optional[bool] = None
    reported_at: datetime

    model_config = {
        "from_attributes": True  # ✅ v2
    }

class Complaint(ComplaintBase):
    id: int
    reported_at: datetime

    model_config = {
        "from_attributes": True  # ✅ v2
    }


# -------------------- ATTENDANCE --------------------
class AttendanceRecordBase(BaseModel):
    employee_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: str
    hours_worked: Optional[Decimal] = 0
    notes: Optional[str] = None
    check_in_location: Optional[str] = None
    check_out_location: Optional[str] = None


class AttendanceRecordCreate(AttendanceRecordBase):
    pass

class AttendanceRecordResponse(AttendanceRecordBase):
    id: int

    model_config = {
        "from_attributes": True  # ✅ v2
    }


class AttendanceRecord(AttendanceRecordBase):
    id: int

    model_config = {
        "from_attributes": True  # ✅ v2
    }


# -------------------- LEAVE --------------------
class LeaveRequestBase(BaseModel):
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    total_days: int
    reason: str
    status: Optional[str] = "pending"
    approved_by: Optional[int] = None
    approval_notes: Optional[str] = None


class LeaveRequestCreate(LeaveRequestBase):
    pass


class LeaveRequest(LeaveRequestBase):
    id: int
    requested_at: datetime
    processed_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True  # ✅ v2
    }
