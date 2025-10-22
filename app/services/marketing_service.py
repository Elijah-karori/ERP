from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import List, Optional
from app.models.marketing import Campaign, Lead
from app.models.finance import CustomerSatisfaction
import logging
from app.services.workflow_service import WorkflowService
from app.models.marketing import Campaign
from app.models.user import User

logger = logging.getLogger(__name__)

class MarketingService:
    """Manage campaigns, leads, and satisfaction analytics"""

    @staticmethod
    def create_campaign(db: Session, name: str, start_date: date, end_date: date, budget: float, description: str = None):
        campaign = Campaign(
            name=name, start_date=start_date, end_date=end_date,
            budget=budget, description=description
        )
        db.add(campaign)
        db.commit()
        db.refresh(campaign)
        return campaign

    @staticmethod
    def record_lead(db: Session, name: str, phone: str, email: Optional[str] = None,
                    company: Optional[str] = None, source: str = "other",
                    status: str = "new", notes: Optional[str] = None):
        lead = Lead(
            name=name,
            phone=phone,
            email=email,
            company=company,
            source=source,
            status=status,
            notes=notes,
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)
        return lead

    @staticmethod
    def calculate_campaign_performance(db: Session, campaign_id: int):
        leads = db.query(Lead).filter(Lead.campaign_id == campaign_id).all()
        conversions = [l for l in leads if l.status == "converted"]
        csat_avg = (
            db.query(CustomerSatisfaction)
            .join(Lead, Lead.customer_name == CustomerSatisfaction.customer_name)
            .filter(Lead.campaign_id == campaign_id)
            .with_entities(func.avg(CustomerSatisfaction.rating))
            .scalar()
        )
        return {
            "total_leads": len(leads),
            "conversions": len(conversions),
            "conversion_rate": round(len(conversions) / len(leads) * 100, 2) if leads else 0,
            "avg_csat": round(csat_avg or 0, 2)
        }

    
    @staticmethod
    def approve_campaign_with_workflow(db: Session, campaign_id: int, approver_id: int, approve: bool, comment: str = None):
        """Approve or reject marketing campaign"""
        campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
        if not campaign:
            raise ValueError("Campaign not found")

        wf = WorkflowService(db)
        if approve:
            WorkflowService.advance_stage(
                db=db,
                related_model="campaign",
                related_id=campaign.id,
                actor_id=approver_id,
                action="approve",
            )
            campaign.status = "approved"
        else:
            WorkflowService.advance_stage(
                db=db,
                related_model="campaign",
                related_id=campaign.id,
                actor_id=approver_id,
                action="reject",
            )
            campaign.status = "rejected"
            campaign.status = "rejected"

        db.commit()
        db.refresh(campaign)
        return campaign
