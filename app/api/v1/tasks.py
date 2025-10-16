from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Any
from datetime import datetime
from sqlalchemy.sql import func
from app.core.database import get_db
from app.core.deps import get_current_active_user, require_permissions
from app.models.user import User
from app.models.project import Task, TaskItem, TaskStatus, Project
from app.models.inventory import Product
from app.schemas.task import TaskCreate, TaskUpdate, TaskUpdateBOM, Task as TaskSchema

router = APIRouter()

@router.post("/", response_model=TaskSchema, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["tasks:write"]))
):
    """Create new task with bill of materials"""
    # Verify project exists
    project = db.query(Project).filter(Project.id == task_data.project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Create task
    task_dict = task_data.model_dump(exclude={"items"})
    task = Task(**task_dict, status=TaskStatus.PENDING)
    db.add(task)
    db.flush()  # Get task.id before creating items
    
    # Create task items (BOM)
    for item_data in task_data.items:
        # Verify product exists
        product = db.query(Product).filter(Product.id == item_data.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product {item_data.product_id} not found"
            )
        
        task_item: Any = TaskItem(
            task_id=task.id,
            product_id=item_data.product_id,
            quantity_required=item_data.quantity_required,
            quantity_used=0
        )
        db.add(task_item)
    
    db.commit()
    db.refresh(task)
    return task

@router.get("/", response_model=List[TaskSchema])
async def list_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    project_id: Optional[int] = None,
    technician_id: Optional[int] = None,
    status: Optional[TaskStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List tasks with filtering"""
    query = db.query(Task)
    
    # Technicians can only see their own tasks
    if "tasks:read" in [p for role in current_user.roles for p in role.permissions]:
        pass  # Can see all tasks
    else:
        # Technicians see only their assigned tasks
        query = query.filter(Task.technician_id == current_user.id)
    
    if project_id:
        query = query.filter(Task.project_id == project_id)
    
    if technician_id:
        query = query.filter(Task.technician_id == technician_id)
    
    if status:
        query = query.filter(Task.status == status)
    
    tasks = query.offset(skip).limit(limit).all()
    return tasks

@router.get("/{task_id}", response_model=TaskSchema)
async def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get task by ID"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check if user can access this task
    can_access = (
        any("tasks:read" in role.permissions for role in current_user.roles) or
        bool(task.technician_id == current_user.id)
    )
    
    if not can_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this task"
        )
    
    return task

@router.patch("/{task_id}", response_model=TaskSchema)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update task (technicians can update their own tasks)"""
    task:Any = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permissions
    has_write_permission = any("tasks:write" in role.permissions for role in current_user.roles)
    has_update_own = any("tasks:update_own" in role.permissions for role in current_user.roles)
    is_own_task = bool(task.technician_id == current_user.id)
    
    can_update = bool(has_write_permission or (is_own_task and has_update_own))
    
    if not can_update:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )
    
    # Update fields
    for field, value in task_data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    # Auto-set timestamps
    if task_data.status == TaskStatus.IN_PROGRESS and task.started_at is None:
        task.started_at = datetime.utcnow()
    elif task_data.status == TaskStatus.COMPLETED and task.completed_at is None:
        task.completed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(task)
    return task

@router.post("/{task_id}/update-bom", response_model=TaskSchema)
async def update_task_bom(
    task_id: int,
    bom_data: TaskUpdateBOM,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Technician updates quantities used in BOM"""
    task:Any = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Only assigned technician can update BOM
    if bool(task.technician_id) != bool(current_user.id) or task.technician_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only assigned technician can update BOM"
        )
    
    # Update task items
    for item_update in bom_data.items:
        task_item = db.query(TaskItem).filter(
            TaskItem.task_id == task_id,
            TaskItem.product_id == item_update["product_id"]
        ).first()
        
        if task_item:
            task_item.quantity_used = item_update["quantity_used"]
            
            # Update inventory
            product = db.query(Product).filter(
                Product.id == item_update["product_id"]
            ).first()
            if product:
                product.quantity_in_stock -= item_update["quantity_used"]
    
    # Mark as awaiting approval
    task.status = TaskStatus.AWAITING_APPROVAL
    
    db.commit()
    db.refresh(task)
    return task

@router.post("/{task_id}/approve-bom", response_model=TaskSchema)
async def approve_task_bom(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions(["finance:write", "procurement:write"]))
):
    """Finance/Procurement approves BOM"""
    task:Any = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if task.status.is_(TaskStatus.AWAITING_APPROVAL) is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not awaiting approval"
        )
    
    task.bom_approved.is_(True)
    task.bom_approved_by = current_user.id
    task.status = TaskStatus.COMPLETED.value
    
    # Update project actual cost
    total_cost = sum(
        item.quantity_used * db.query(Product).get(item.product_id).unit_price # type: ignore
        for item in task.task_items
    )
    task.project.actual_cost += total_cost
    
    db.commit()
    db.refresh(task)
    return task
