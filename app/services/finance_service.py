# app/services/finance_service.py
from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
import logging

from app.models.finance import BOMVariance, ProjectFinancials
from app.models.project import Task, TaskItem
from app.models.inventory import Product
from app.models.user import User
from app.models.workflow import (
    WorkflowDefinition, WorkflowStage,
    WorkflowInstance, WorkflowAction,
    WorkflowStatus, WorkflowActionType
)
from app.services.workflow_service import WorkflowService
# must exist
# WorkflowAction model is optional; if not present remove related code below
try:
    from app.models.workflow import WorkflowAction
except Exception:
    WorkflowAction = None

logger = logging.getLogger(__name__)

class FinanceService:
    """Service for financial calculations and variance management"""

    @staticmethod
    def calculate_task_material_cost(db: Session, task_id: int) -> Decimal:
        """Calculate Cost of Goods Used (COGU) for a task"""
        task_items = db.query(TaskItem).filter(TaskItem.task_id == task_id).all()

        total_cost = Decimal('0.00')

        # cache all products used in inventory to avoid N+1 queries
        product_map = {p.id: p for p in db.query(Product).all()}

        for item in task_items:
            product = product_map.get(item.product_id)
            if not product:
                logger.warning(f"Product {item.product_id} not found for task {task_id}")
                continue
            item_cost = Decimal(str(item.quantity_used)) * Decimal(str(product.unit_price))
            total_cost += item_cost

        return total_cost

    @staticmethod
    def detect_variances(db: Session, task_id: int) -> List[BOMVariance]:
        """Detect and create variance records when actual != expected"""
        task_items = db.query(TaskItem).filter(TaskItem.task_id == task_id).all()
        variances = []
        product_map = {p.id: p for p in db.query(Product).all()}

        try:
            for item in task_items:
                if item.quantity_used != item.quantity_required:
                    variance_qty = item.quantity_used - item.quantity_required

                    product = product_map.get(item.product_id)
                    if not product:
                        continue

                    variance_cost = Decimal(str(variance_qty)) * Decimal(str(product.unit_price))
                    variance_percent = (
                        (Decimal(str(variance_qty)) / Decimal(str(item.quantity_required))) * 100
                        if item.quantity_required > 0 else Decimal('0.00')
                    )

                    variance = BOMVariance(
                        task_id=task_id,
                        product_id=item.product_id,
                        expected_qty=item.quantity_required,
                        actual_qty=item.quantity_used,
                        variance_qty=variance_qty,
                        variance_cost=variance_cost,
                        variance_percent=variance_percent,
                        approved=False
                    )
                    db.add(variance)
                    variances.append(variance)

            if variances:
                task = db.query(Task).filter(Task.id == task_id).first()
                if task:
                    task.has_variances = True

            db.commit()
        except Exception as e:
            db.rollback()
            logger.exception("Error detecting variances")
            raise

        return variances

    @staticmethod
    def approve_variance(db: Session, variance_id: int, approver_id: int, approved: bool, notes: Optional[str] = None):
        """Finance approves or rejects a variance"""
        variance = db.query(BOMVariance).filter(BOMVariance.id == variance_id).first()
        if not variance:
            raise ValueError("Variance not found")

        try:
            variance.approved = approved
            variance.approver_id = approver_id
            variance.approval_notes = notes
            variance.approved_at = datetime.utcnow()

            db.commit()
            db.refresh(variance)

            # Workflow integration (advance stage) -- WorkflowService must provide this method
            try:
                WorkflowService.advance_stage(
                    db=db,
                    related_model="BOMVariance",
                    related_id=variance.id,
                    actor_id=approver_id,
                    action="approve" if approved else "reject"
                )
            except Exception as wf_e:
                logger.warning(f"Workflow advance failed for variance {variance.id}: {wf_e}")

            # Optional audit action if model exists
            if WorkflowAction is not None:
                try:
                    action = WorkflowAction(
                        workflow_instance_id=getattr(variance, "workflow_instance_id", None),
                        action="approve" if approved else "reject",
                        performed_by=approver_id,
                        remarks=notes
                    )
                    db.add(action)
                    db.commit()
                except Exception:
                    db.rollback()
                    logger.warning("Failed to write workflow action audit")

            # Recalculate project financials after approval (if approved)
            try:
                if approved and getattr(variance, "task", None) and getattr(variance.task, "project_id", None):
                    FinanceService.calculate_project_financials(db, variance.task.project_id)
            except Exception as calc_e:
                logger.warning(f"Failed to recalc financials after variance approval: {calc_e}")

        except Exception:
            db.rollback()
            logger.exception("Failed to approve variance")
            raise

        return variance

    @staticmethod
    def calculate_project_financials(db: Session, project_id: int) -> ProjectFinancials:
        """Calculate comprehensive project financial metrics"""
        from app.models.project import Project

        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError("Project not found")

        try:
            financials = db.query(ProjectFinancials).filter(ProjectFinancials.project_id == project_id).first()
            if not financials:
                financials = ProjectFinancials(project_id=project_id)
                db.add(financials)

            material_cost = Decimal('0.00')
            labor_cost = Decimal('0.00')

            # cache product data just-in-time inside calculate_task_material_cost
            for task in project.tasks:
                material_cost += FinanceService.calculate_task_material_cost(db, task.id)
                if getattr(task, "labor_cost", None):
                    labor_cost += Decimal(str(task.labor_cost))

            overhead_cost = (material_cost + labor_cost) * Decimal('0.15')
            total_cost = material_cost + labor_cost + overhead_cost
            revenue = Decimal(str(project.budget or 0))
            gross_margin = revenue - total_cost
            margin_percent = (gross_margin / revenue * 100) if revenue > 0 else Decimal('0.00')

            financials.material_cost = material_cost
            financials.labor_cost = labor_cost
            financials.overhead_cost = overhead_cost
            financials.total_cost = total_cost
            financials.revenue = revenue
            financials.gross_margin = gross_margin
            financials.margin_percent = margin_percent

            db.commit()
            db.refresh(financials)
        except Exception:
            db.rollback()
            logger.exception("Failed to calculate project financials")
            raise

        return financials

    @staticmethod
    def get_pending_variances(db: Session, limit: int = 50) -> List[BOMVariance]:
        """Get all variances pending approval"""
        try:
            return db.query(BOMVariance).filter(BOMVariance.approved == False).order_by(BOMVariance.created_at.desc()).limit(limit).all()
        except Exception:
            logger.exception("Failed to fetch pending variances")
            return []
            
    @staticmethod
    def approve_variance_with_workflow(db: Session, variance_id: int, approver: User, approved: bool, notes: str = None):
            variance = db.query(BOMVariance).filter(BOMVariance.id == variance_id).first()
            if not variance:
                raise HTTPException(status_code=404, detail="Variance not found")
    
            variance.approved = approved
            variance.approver_id = approver.id
            variance.approval_notes = notes
            variance.approved_at = datetime.utcnow()
            db.commit()
    
            # Update workflow
            instance = db.query(WorkflowInstance).filter_by(related_model="bom_variance", related_id=variance_id).first()
            if instance:
                action =  WorkflowActionType.approve if approved else WorkflowActionType.reject
                WorkflowService.perform_action(db, instance.id, approver, action, notes)
    
            return variance
