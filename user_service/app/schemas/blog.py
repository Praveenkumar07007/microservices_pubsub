from pydantic import BaseModel
from datetime import datetime


class BlogCreate(BaseModel):
    title: str
    description: str


class BlogResponse(BlogCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
