from pydantic import BaseModel, Field
from datetime import datetime

class TaskResponse(BaseModel):
    id: int
    subject: str = Field(default=None)
    content: str 
    is_complete: bool = Field(default=False)
    deadline: datetime 


class TaskUpdate(BaseModel):
    subject: str | None = None
    content: str | None = None 
    is_complete: bool | None = None 
    deadline: datetime | None = None