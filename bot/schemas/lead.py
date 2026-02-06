from pydantic import BaseModel
from typing import Optional

class Lead(BaseModel):
    text: str
    type: str = "unknown"
    service: Optional[str] = None
    budget: Optional[int] = None
    deadline: Optional[str] = None
    contact: Optional[str] = None
    score: Optional[int] = None
    summary: Optional[str] = None
