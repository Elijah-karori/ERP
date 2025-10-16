from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from app.models.finance import BOMVariance, ProjectFinancials
from app.models.project import Task, TaskItem
from app.models.inventory import Product
import logging

logger = logging.getLogger(__name__)

class FinanceService:
    """Service for financial calculations and variance management"""
    
    @staticmethod
    def calculate_task_material_cost(db: Session, task_id: int) -> Decimal:
        """Calculate Cost of Goods Used (COGU) for a task"""
        task_items = db.query(TaskItem).filter(TaskItem.task_id == task_id).all()
        
        total_cost = Decimal('0.00')
        for item in task_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                item_cost = Decimal(str(item.quantity_used)) * product.unit_price
                total_cost += item_cost
        
        return total_cost
    
    @staticmethod
    def detect_variances(db: Session, task_id: int) -> List[BOMVariance]:
        """Detect and create variance records when actual != expected"""
        task_items = db.query(TaskItem).filter(TaskItem.task_id == task_id).all()
        variances = []
        
        for item in task_items:
            if item.quantity_used != item.quantity_required:
                variance_qty = item.quantity_used - item.quantity_required
                
                # Get product price
                product = db.query(Product).filter(Product.id == item.product_id).first()
                if not product:
                    continue
                
                variance_cost = Decimal(str(variance_qty)) * product.unit_price
                variance_percent = (Decimal(str(variance_qty)) / Decimal(str(item.quantity_required))) * 100 if item.quantity_required > 0 else 0
                
                # Create variance record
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
        return variances
    
    @staticmethod
    def approve_variance(db: Session, variance_id: int, approver_id: int, approved: bool, notes: Optional[str] = None):
        """Finance approves or rejects a variance"""
        variance = db.query(BOMVariance).filter(BOMVariance.id == variance_id).first()
        if not variance:
            raise ValueError("Variance not found")
        
        variance.approved = approved
        variance.approver_id = approver_id
        variance.approval_notes = notes
        variance.approved_at = datetime.utcnow()
        
        db.commit()
        db.refresh(variance)
        
        return variance
    
    @staticmethod
    def calculate_project_financials(db: Session, project_id: int) -> ProjectFinancials:
        """Calculate comprehensive project financial metrics"""
        from app.models.project import Project
        
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError("Project not found")
        
        # Get or create financials record
        financials = db.query(ProjectFinancials).filter(
            ProjectFinancials.project_id == project_id
        ).first()
        
        if not financials:
            financials = ProjectFinancials(project_id=project_id)
            db.add(financials)
        
        # Calculate material cost (sum of all task material costs)
        material_cost = Decimal('0.00')
        labor_cost = Decimal('0.00')
        
        for task in project.tasks:
            # Material cost
            task_material = FinanceService.calculate_task_material_cost(db, task.id)
            material_cost += task_material
            
            # Labor cost (if tracked)
            if task.labor_cost:
                labor_cost += task.labor_cost
        
        # Overhead (example: 15% of material + labor)
        overhead_cost = (material_cost + labor_cost) * Decimal('0.15')
        
        # Total cost
        total_cost = material_cost + labor_cost + overhead_cost
        
        # Revenue (from customer invoice or project budget)
        revenue = project.budget if project.budget else Decimal('0.00')
        
        # Gross margin
        gross_margin = revenue - total_cost
        margin_percent = (gross_margin / revenue * 100) if revenue > 0 else Decimal('0.00')
        
        # Update financials
        financials.material_cost = material_cost
        financials.labor_cost = labor_cost
        financials.overhead_cost = overhead_cost
        financials.total_cost = total_cost
        financials.revenue = revenue
        financials.gross_margin = gross_margin
        financials.margin_percent = margin_percent
        
        db.commit()
        db.refresh(financials)
        
        return financials
    
    @staticmethod
    def get_pending_variances(db: Session, limit: int = 50) -> List[BOMVariance]:
        """Get all variances pending approval"""
        return db.query(BOMVariance).filter(
            BOMVariance.approved == False
        ).order_by(BOMVariance.created_at.desc()).limit(limit).all()
