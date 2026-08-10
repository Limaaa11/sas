from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VALID_TYPES = {"budget_limit", "anomaly"}
VALID_CHANNELS = {"email", "slack", "discord", "telegram", "webhook"}


class AlertCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: str = "budget_limit"
    threshold_usd: float = Field(..., ge=0)
    channel: str
    config: dict = Field(default_factory=dict)

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v not in VALID_TYPES:
            raise ValueError(f"type must be one of {sorted(VALID_TYPES)}")
        return v

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        if v not in VALID_CHANNELS:
            raise ValueError(f"channel must be one of {sorted(VALID_CHANNELS)}")
        return v


class AlertUpdate(BaseModel):
    name: str | None = None
    threshold_usd: float | None = Field(default=None, ge=0)
    is_active: bool | None = None
    config: dict | None = None


class AlertOut(BaseModel):
    id: UUID
    name: str
    type: str
    threshold_usd: float
    channel: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
