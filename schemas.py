from pydantic import BaseModel, Field, EmailStr, ConfigDict, FutureDatetime
from enum import Enum


class TaskStatus(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskSort(str, Enum):
    created_at = "created_at"
    deadline = "deadline"


class TaskCreate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)
    subject: str = Field(default=None)
    content: str 
    status: TaskStatus = TaskStatus.todo
    deadline: FutureDatetime 

class TaskResponse(TaskCreate):
    id: int
    user_id: int
    author: UserPublic


class TaskUpdate(BaseModel):
    subject: str | None = None
    content: str | None = None 
    status: TaskStatus | None = None 
    deadline: FutureDatetime | None = None


class UserBase(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr = Field(max_length=120)

class UserCreate(UserBase):
    password: str = Field(min_length=8)

class UserPublic(UserBase):
    id: int
    username: str

class UserPrivate(UserPublic):
    email: EmailStr

class UserUpdate(BaseModel):
    username: str | None = None
    email: EmailStr | None = None


class AddWatcherRequest(BaseModel):
    user_id: int


class WatcherResponse(BaseModel):
    watcher: list[UserPublic]


class Token(BaseModel):
    token_type: str
    access_token: str
    

class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(max_length=120)


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)