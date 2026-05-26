from pydantic import BaseModel, Field
from typing import Optional, Literal


CourseStatus = Literal["draft", "published", "archived"]


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    status: CourseStatus = "draft"


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[CourseStatus] = None


class CourseModuleCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    sort_order: int = 0


class CourseModuleUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None


class CourseLessonCreate(BaseModel):
    title: str = Field(..., min_length=1)
    content: Optional[str] = None
    document_id: Optional[str] = None
    sort_order: int = 0


class CourseLessonUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    document_id: Optional[str] = None
    sort_order: Optional[int] = None