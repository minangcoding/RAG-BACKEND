from pydantic import BaseModel, Field
from typing import Optional, List


class LessonLearnedCreate(BaseModel):
    title: str = Field(..., min_length=1)
    event_name: Optional[str] = None
    problem: Optional[str] = None
    what_worked: Optional[str] = None
    what_failed: Optional[str] = None
    root_cause: Optional[str] = None
    recommendation: Optional[str] = None
    tags: Optional[List[str]] = []


class LessonLearnedUpdate(BaseModel):
    title: Optional[str] = None
    event_name: Optional[str] = None
    problem: Optional[str] = None
    what_worked: Optional[str] = None
    what_failed: Optional[str] = None
    root_cause: Optional[str] = None
    recommendation: Optional[str] = None
    tags: Optional[List[str]] = None