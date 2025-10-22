from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.user import User
from app.core.deps import get_current_user
from app.services.marketing_service import MarketingService
from app.schemas.marketing import CampaignCreate, LeadCreate

router = APIRouter()

@router.post("/campaigns", status_code=status.HTTP_201_CREATED)
def create_campaign(
    data: CampaignCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return MarketingService.create_campaign(db, **data.model_dump())

@router.post("/leads", status_code=status.HTTP_201_CREATED)
def record_lead(
    data: LeadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return MarketingService.record_lead(db, **data.model_dump())

@router.get("/campaigns/{campaign_id}/performance")
def get_campaign_performance(
    campaign_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return MarketingService.calculate_campaign_performance(db, campaign_id)
