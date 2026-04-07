from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class ParseIntentRequest(BaseModel):
    instruction: str = Field(min_length=3)


class TriggerSpec(BaseModel):
    type: str
    time_utc: str


class ActionSpec(BaseModel):
    type: str
    payload: dict = Field(default_factory=dict)


class WorkflowSpec(BaseModel):
    name: str
    trigger: TriggerSpec
    action: ActionSpec


class ParseIntentResponse(BaseModel):
    workflow: WorkflowSpec


class WorkflowCreate(BaseModel):
    name: str
    instruction: str
    schedule_type: str = "daily_at"
    schedule_time_utc: str = "09:00"
    action_type: str = "create_log_entry"
    action_payload: dict = Field(default_factory=dict)
    is_active: bool = True


class WorkflowRead(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    instruction: str
    schedule_type: str
    schedule_time_utc: str
    action_type: str
    action_payload: dict
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ExecutionLogRead(BaseModel):
    id: UUID
    workflow_id: UUID
    status: str
    message: str
    metadata_json: dict
    started_at: datetime
    finished_at: datetime

    class Config:
        from_attributes = True


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
