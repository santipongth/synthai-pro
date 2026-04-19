from typing import TypeVar, Generic, Optional, Any, Dict, List
from pydantic import BaseModel

T = TypeVar("T")

class ResponseBase(BaseModel, Generic[T]):
    success: bool = True
    message: str = ""
    data: Optional[T] = None
    meta: Optional[Dict[str, Any]] = None
    errors: Optional[List[Any]] = None

class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20
    total: int = 0
    total_pages: int = 0
