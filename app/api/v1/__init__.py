# ============================================================================
# FILE: app/api/v1/__init__.py (UPDATE)
# ============================================================================
from fastapi import APIRouter
from app.api.v1 import auth, hr, projects, tasks, inventory, scrapers, finance, technicians, users,workflow
 

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(scrapers.router, prefix="/scrapers", tags=["scrapers"])
api_router.include_router(finance.router, prefix="/finance", tags=["finance"])
api_router.include_router(technicians.router, prefix="/technicians", tags=["technicians"])
api_router.include_router(hr.router, prefix="/hr", tags=["hr"])  # New HR router inclusion
api_router.include_router(users.router, prefix="/users", tags=["users"])  # User management routes
api_router.include_router(workflow.router, prefix="/workflows", tags=["workflows"])  # Workflow routes