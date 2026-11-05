from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class TaskType(StrEnum):
    TODO = "todo"
    REMINDER = "reminder"
    EVENT = "event"

class TaskStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"

class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr

class UserRead(UserCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class TaskCreate(BaseModel):
    user_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    task_type: TaskType = TaskType.TODO
    scheduled_at: datetime | None = None

    @model_validator(mode="after")
    def timing_for_non_todos(self):
        if self.task_type in {TaskType.REMINDER, TaskType.EVENT} and not self.scheduled_at:
            raise ValueError("scheduled_at is required for reminders and events")
        return self

class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    task_type: TaskType | None = None
    scheduled_at: datetime | None = None
    status: TaskStatus | None = None

class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    title: str
    description: str | None
    task_type: TaskType
    scheduled_at: datetime | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

class ChatRequest(BaseModel):
    user_id: int
    message: str = Field(min_length=1, max_length=8000)

class ChatMessageRead(BaseModel):
    id: int
    user_id: int
    role: str
    content: str
    created_at: datetime
