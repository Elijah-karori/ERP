import pytest
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.models.hr import OrgUnitType, EngagementType
from app.models.workflow import WorkflowDefinition, WorkflowStage
from app.models.user import User
from app.core.database import SessionLocal

@pytest.fixture(autouse=True)
def ensure_tester_user():
    db = SessionLocal()
    user = db.query(User).filter_by(id=1).first()
    if not user:
        user = User(id=1, email="tester@example.com", full_name="Tester", hashed_password="fake", is_active=True)
        db.add(user)
        db.commit()
    db.close()

def test_leave_management_flow(client, auth_header):
    # 1. Create Organization Units
    resp = client.post("/api/v1/hr/org-units", json={
        "name": "Acme Corp",
        "unit_type": "company"
    }, headers=auth_header)
    assert resp.status_code == 201
    company_id = resp.json()["id"]

    resp = client.post("/api/v1/hr/org-units", json={
        "name": "Engineering",
        "unit_type": "department",
        "parent_id": company_id
    }, headers=auth_header)
    assert resp.status_code == 201
    dept_id = resp.json()["id"]

    # 2. Create Employee
    resp = client.post("/api/v1/hr/employees", json={
        "user_id": 1,
        "employee_code": "EMP001",
        "engagement_type": "FULL_TIME",
        "hire_date": str(date.today()),
        "organization_unit_id": dept_id
    }, headers=auth_header)
    assert resp.status_code == 201
    emp_id = resp.json()["id"]

    # 3. Create Leave Type
    resp = client.post("/api/v1/hr/leave-types", json={
        "name": "Annual Leave",
        "default_annual_allocation": 21
    }, headers=auth_header)
    assert resp.status_code == 201
    lt_id = resp.json()["id"]

    # 4. Allocate Leave
    resp = client.post("/api/v1/hr/leave-allocations", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "year": date.today().year,
        "total_days": 21
    }, headers=auth_header)
    assert resp.status_code == 201

    # 5. Submit Leave Request
    start_date = date.today() + timedelta(days=7)
    end_date = start_date + timedelta(days=2)
    resp = client.post("/api/v1/hr/leave-requests", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "start_date": str(start_date),
        "end_date": str(end_date),
        "total_days": 3,
        "reason": "Vacation"
    }, headers=auth_header)
    assert resp.status_code == 201
    leave_req_id = resp.json()["id"]

    # 6. Check Leave Request exists
    resp = client.get(f"/api/v1/hr/leave-requests?employee_id={emp_id}", headers=auth_header)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["status"] == "pending"

    # 7. Verify Workflow was created
    from app.models.workflow import WorkflowInstance
    db = SessionLocal()
    wf = db.query(WorkflowInstance).filter_by(related_id=leave_req_id, related_model="LeaveRequest").first()
    assert wf is not None
    assert wf.current_stage.name == "HR Approval" # Since we didn't set manager/dept lead in this simple setup
    db.close()

def test_leave_accrual_proration():
    from app.services.hr_service import HRService
    from app.models.hr import EmployeeProfile, LeaveType
    from datetime import date

    emp = EmployeeProfile(hire_date=date(2024, 7, 1)) # Hired mid-year
    lt = LeaveType(default_annual_allocation=12)

    accrual = HRService.calculate_accrual(emp, lt, calculation_date=date(2024, 12, 31))
    # 12 days / 12 months * 6 months = 6 days
    assert accrual == 6

def test_insufficient_leave_balance(client, auth_header):
    # 1. Create Employee
    resp = client.post("/api/v1/hr/employees", json={
        "user_id": 1,
        "employee_code": "EMP002",
        "engagement_type": "FULL_TIME",
        "hire_date": str(date.today())
    }, headers=auth_header)
    assert resp.status_code == 201
    emp_id = resp.json()["id"]

    # 2. Create Leave Type
    resp = client.post("/api/v1/hr/leave-types", json={
        "name": "Sick Leave",
        "default_annual_allocation": 5
    }, headers=auth_header)
    assert resp.status_code == 201
    lt_id = resp.json()["id"]

    # 3. Allocate Leave
    resp = client.post("/api/v1/hr/leave-allocations", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "year": date.today().year,
        "total_days": 5
    }, headers=auth_header)
    assert resp.status_code == 201

    # 4. Submit Leave Request with too many days
    start_date = date.today() + timedelta(days=7)
    end_date = start_date + timedelta(days=10)
    resp = client.post("/api/v1/hr/leave-requests", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "start_date": str(start_date),
        "end_date": str(end_date),
        "total_days": 11,
        "reason": "Too long"
    }, headers=auth_header)
    assert resp.status_code == 400
    assert "Insufficient leave balance" in resp.json()["detail"]
