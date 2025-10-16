import pytest
from httpx import AsyncClient
from app.main import app
from app.core.security import create_access_token
from app.models.user import User
from app.models.hr import EmployeeProfile, RateCard, AttendanceRecord
from app.core.database import get_db
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
import json

# -----------------------------
# Fixtures
# -----------------------------
@pytest.fixture
async def test_user(db_session: Session):
    """Create a test user"""
    user = User(
        email="elijakarori23@gmail.com",
        full_name="Elijah Karori",
        hashed_password="hashedpassword"  # replace with proper hash in production
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.fixture
async def client():
    """Async FastAPI test client"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

# -----------------------------
# Helper function
# -----------------------------
def auth_header(user_id: int):
    token = create_access_token({"sub": user_id})
    return {"Authorization": f"Bearer {token}"}

# -----------------------------
# Test HR Module Workflow
# -----------------------------
@pytest.mark.asyncio
async def test_hr_workflow(client: AsyncClient, test_user: User, db_session: Session):
    user_id = test_user.id

    # 1️⃣ Create Employee Profile
    employee_payload = {
        "user_id": user_id,
        "employee_code": "TECH-001",
        "engagement_type": "task_based",
        "department": "Field Operations",
        "designation": "Senior Technician",
        "hire_date": "2024-01-01",
        "emergency_contact_name": "Jane Doe",
        "emergency_contact_phone": "+254712345678",
        "bank_name": "KCB Bank",
        "bank_account": "1234567890",
        "certification_level": "Level 2"
    }

    response = await client.post("/api/v1/hr/employees", headers=auth_header(user_id), json=employee_payload)
    assert response.status_code == 201
    employee_data = response.json()
    assert employee_data["employee_code"] == "TECH-001"
    employee_id = employee_data["id"]

    # 2️⃣ Create Rate Card
    rate_card_payload = {
        "employee_id": employee_id,
        "engagement_type": "task_based",
        "base_rate": 3000,
        "rate_unit": "per_task",
        "skill_multiplier": 1.2,
        "certification_bonus": 500,
        "tax_rate": 15,
        "insurance_deduction": 200,
        "valid_from": "2025-01-01",
        "notes": "Standard technician rate"
    }
    response = await client.post("/api/v1/hr/rate-cards", headers=auth_header(user_id), json=rate_card_payload)
    assert response.status_code == 201
    rate_card_data = response.json()
    assert rate_card_data["base_rate"] == 3000

    # 3️⃣ Record Attendance (10 days)
    for i in range(1, 11):
        date_str = f"2025-10-{i:02d}"
        attendance_payload = {
            "employee_id": employee_id,
            "date": date_str,
            "status": "present",
            "check_in": f"{date_str}T08:00:00",
            "check_out": f"{date_str}T17:00:00",
            "check_in_location": "Nairobi Office"
        }
        response = await client.post("/api/v1/hr/attendance", headers=auth_header(user_id), json=attendance_payload)
        assert response.status_code == 201

    # 4️⃣ Calculate Payout
    payout_payload = {
        "employee_id": employee_id,
        "period_start": "2025-10-01",
        "period_end": "2025-10-11"
    }
    response = await client.post("/api/v1/hr/payouts/calculate", headers=auth_header(user_id), json=payout_payload)
    assert response.status_code == 201
    payout_data = response.json()
    assert "gross_amount" in payout_data
    assert "net_amount" in payout_data
    payout_id = payout_data["id"]

    # 5️⃣ Approve Payout
    approve_payload = {"approved": True, "notes": "Approved for payment"}
    response = await client.post(f"/api/v1/hr/payouts/{payout_id}/approve", headers=auth_header(user_id), json=approve_payload)
    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    # 6️⃣ Generate Performance Report
    response = await client.get(
        f"/api/v1/hr/reports/employee-performance/{employee_id}?period_start=2025-10-01&period_end=2025-10-11",
        headers=auth_header(user_id)
    )
    assert response.status_code == 200
    report_data = response.json()
    assert "performance" in report_data
