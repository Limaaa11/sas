from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    monthly_budget_usd: float = Field(default=0, ge=0)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    monthly_budget_usd: float | None = Field(default=None, ge=0)


class ProjectOut(BaseModel):
    id: UUID
    name: str
    monthly_budget_usd: float
    currency: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiKeyCreated(BaseModel):
    id: str
    key: str = Field(..., description="Full secret, shown only once")
    hmac_secret: str = Field(..., description="Signs /v1/ingest requests. Shown only once")
    key_prefix: str
    created_at: datetime


class ApiKeyOut(BaseModel):
    id: UUID
    name: str
    key_prefix: str
    created_at: datetime
    last_used_at: datetime | None
    is_active: bool

    model_config = {"from_attributes": True}
