# =====================================================================
# FILE: app/schemas/marketing.py
# =====================================================================
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal
from enum import Enum


# ==============================================================
# ENUMS (mirror SQLAlchemy)
# ==============================================================

class LeadStatus(str, Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    PROPOSAL_SENT = "proposal_sent"
    NEGOTIATION = "negotiation"
    CONVERTED = "converted"
    LOST = "lost"


class LeadSource(str, Enum):
    WEBSITE = "website"
    REFERRAL = "referral"
    SOCIAL_MEDIA = "social_media"
    COLD_CALL = "cold_call"
    WALK_IN = "walk_in"
    OTHER = "other"


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


# ==============================================================
# LEAD SCHEMAS
# ==============================================================

class LeadBase(BaseModel):
    name: str
    email: Optional[str] = None
    phone: str
    company: Optional[str] = None
    source: LeadSource
    status: Optional[LeadStatus] = LeadStatus.NEW
    notes: Optional[str] = None


class LeadCreate(LeadBase):
    assigned_to: Optional[int] = None
    converted_to_project_id: Optional[int] = None


class LeadRead(LeadBase):
    id: int
    assigned_to: Optional[int]
    converted_to_project_id: Optional[int]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# ==============================================================
# CAMPAIGN SCHEMAS
# ==============================================================

class CampaignBase(BaseModel):
    name: str
    description: Optional[str] = None
    target_leads: Optional[int] = 0
    budget: Optional[Decimal] = 0
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class CampaignCreate(CampaignBase):
    pass


class CampaignRead(CampaignBase):
    id: int
    actual_conversions: Optional[int] = 0
    status: CampaignStatus
    created_at: datetime

    class Config:
        from_attributes = True


# ==============================================================
# CAMPAIGN PERFORMANCE METRICS
# ==============================================================

class CampaignPerformance(BaseModel):
    total_leads: int
    conversions: int
    conversion_rate: float
    avg_csat: float
