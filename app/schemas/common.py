# ============================================================================
# FILE: app/schemas/common.py
# ============================================================================
from pydantic import BaseModel
from typing import List, Optional

class MessageResponse(BaseModel):
    status: str = "success"
    message: str

class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list
