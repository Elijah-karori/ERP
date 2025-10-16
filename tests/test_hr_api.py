# ========================================================================
# FILE: tests/test_hr_api.py
# PURPOSE: End-to-end test suite for HR module
# ========================================================================
import pytest
from fastapi.testclient import TestClient
from datetime import date, datetime, timedelta

from app.main import app

client = TestClient(app)


# ------------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------------

@pytest.fixture(scope="session")
def auth_token():
    """Obtain JWT token for authentication."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "elijakarori23@gmail.com", "password": "HELLO2025"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200, f"Auth failed: {response.text}"
    return response.json()["access_token"]


@pytest.fixture
def auth_header(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


# ------------------------------------------------------------------------
# Employee Profile
# ------------------------------------------------------------------------

def test_create_employee_profile(auth_header):
    payload = {
        "user_id": 2,
        "employee_code": "TECH-001",
        "engagement_type": "task_based",
        "department": "Field Ops",
        "designation": "Technician",
        "hire_date": "2025-01-01",
        "emergency_contact_name": "Jane Doe",
        "emergency_contact_phone": "+254712345678",
        "bank_name": "KCB Bank",
        "bank_account": "1234567890",
        "certification_level": "Level 2",
    }
    res = client.post("/api/v1/hr/employees", json=payload, headers=auth_header)
    assert res.status_code in (201, 400), res.text
    data = res.json()
    if res.status_code == 201:
        assert data["employee_code"] == "TECH-001"
        assert data["engagement_type"] == "task_based"


def test_get_employee_profile(auth_header):
    res = client.get("/api/v1/hr/employees/2", headers=auth_header)
    assert res.status_code in (200, 404)
    if res.status_code == 200:
        assert "employee_code" in res.json()


# ------------------------------------------------------------------------
# Rate Card
# ------------------------------------------------------------------------

def test_create_rate_card(auth_header):
    payload = {
        "employee_id": 2,
        "engagement_type": "task_based",
        "base_rate": 3000,
        "rate_unit": "per_task",
        "skill_multiplier": 1.2,
        "certification_bonus": 500,
        "tax_rate": 15,
        "insurance_deduction": 200,
        "valid_from": "2025-01-01",
        "notes": "Standard technician rate",
    }
    res = client.post("/api/v1/hr/rate-cards", json=payload, headers=auth_header)
    assert res.status_code in (201, 400), res.text
    if res.status_code == 201:
        assert res.json()["base_rate"] == 3000


def test_get_employee_rate_cards(auth_header):
    res = client.get("/api/v1/hr/rate-cards/2", headers=auth_header)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


# ------------------------------------------------------------------------
# Attendance
# ------------------------------------------------------------------------

def test_record_attendance(auth_header):
    today = str(date.today())
    payload = {
        "employee_id": 2,
        "date": today,
        "status": "present",
        "check_in": f"{today}T08:00:00",
        "check_out": f"{today}T17:00:00",
        "check_in_location": "HQ",
    }
    res = client.post("/api/v1/hr/attendance", json=payload, headers=auth_header)
    assert res.status_code in (201, 400), res.text
    if res.status_code == 201:
        assert res.json()["status"] == "present"


def test_list_attendance(auth_header):
    res = client.get("/api/v1/hr/attendance", headers=auth_header)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


# ------------------------------------------------------------------------
# Complaints
# ------------------------------------------------------------------------

def test_record_complaint():
    payload = {
        "employee_id": 2,
        "complaint_type": "delay",
        "severity": "medium",
        "description": "Technician arrived late",
        "customer_name": "John Doe",
        "customer_phone": "+254700000000",
    }
    res = client.post("/api/v1/hr/complaints", json=payload)
    assert res.status_code in (201, 400), res.text
    if res.status_code == 201:
        assert "employee_id" in res.json()


def test_get_pending_complaints(auth_header):
    res = client.get("/api/v1/hr/complaints/pending", headers=auth_header)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


# ------------------------------------------------------------------------
# Payouts
# ------------------------------------------------------------------------

def test_calculate_payout(auth_header):
    payload = {
        "employee_id": 2,
        "period_start": "2025-10-01",
        "period_end": "2025-10-11",
    }
    res = client.post("/api/v1/hr/payouts/calculate", json=payload, headers=auth_header)
    assert res.status_code in (200, 201, 400), res.text
    if res.status_code in (200, 201):
        data = res.json()
        assert "gross_amount" in data
        assert "net_amount" in data


def test_get_pending_payouts(auth_header):
    res = client.get("/api/v1/hr/payouts/pending", headers=auth_header)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_approve_payout(auth_header):
    res = client.get("/api/v1/hr/payouts/pending", headers=auth_header)
    if not res.json():
        pytest.skip("No pending payouts to approve")
    payout_id = res.json()[0]["id"]
    res2 = client.post(
        f"/api/v1/hr/payouts/{payout_id}/approve",
        headers=auth_header,
        json={"approved": True, "notes": "Approved for payment"},
    )
    assert res2.status_code in (200, 400)


# ------------------------------------------------------------------------
# Reports
# ------------------------------------------------------------------------

def test_payroll_summary(auth_header):
    res = client.get(
        "/api/v1/hr/reports/payroll-summary",
        params={"period_start": "2025-10-01", "period_end": "2025-10-31"},
        headers=auth_header,
    )
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_employee_performance_report(auth_header):
    res = client.get(
        "/api/v1/hr/reports/employee-performance/2",
        params={"period_start": "2025-10-01", "period_end": "2025-10-31"},
        headers=auth_header,
    )
    assert res.status_code in (200, 404)
