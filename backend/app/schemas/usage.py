from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VALID_PROVIDERS = {"openai", "anthropic", "google", "deepseek"}


class UsageLogIngestRequest(BaseModel):
    """Payload sent by the SDK to POST /v1/ingest."""

    api_key: str = Field(..., min_length=8, description="Project API key (pk_live_...)")
    provider: str = Field(..., description="openai | anthropic | google | deepseek")
    model: str = Field(..., min_length=1, max_length=100)
    input_tokens: int = Field(..., ge=0)
    output_tokens: int = Field(..., ge=0)
    latency_ms: int | None = Field(default=None, ge=0)
    status: str = Field(default="success")
    error_code: str | None = None
    request_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        v = v.lower()
        if v not in VALID_PROVIDERS:
            raise ValueError(f"provider must be one of {sorted(VALID_PROVIDERS)}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in {"success", "error"}:
            raise ValueError("status must be 'success' or 'error'")
        return v

    @field_validator("timestamp", mode="before")
    @classmethod
    def default_timestamp(cls, v: datetime | None) -> datetime:
        return v or datetime.now(UTC)


class UsageLogIngestResponse(BaseModel):
    status: str = "queued"
    cost_usd: float
    timestamp_processed: datetime


class DailyCost(BaseModel):
    date: str
    cost: float


class ProviderCost(BaseModel):
    provider: str
    cost: float
    percentage: float


class ModelCost(BaseModel):
    model: str
    cost: float
    tokens: int


class UsageSummary(BaseModel):
    project_id: str
    total_cost_usd: float
    # Spend since the 1st of the current month, independent of the requested
    # from/to window -- monthly_budget_usd is a calendar-month budget, so a
    # "% of budget used" figure computed from total_cost_usd would be wrong
    # for any range other than exactly this month.
    month_to_date_cost_usd: float
    total_tokens: int
    daily_costs: list[DailyCost]
    by_model: list[ModelCost]
    by_provider: list[ProviderCost]


class UsageLogOut(BaseModel):
    id: UUID
    timestamp: datetime
    model: str
    provider: str
    tokens_input: int
    tokens_output: int
    cost_usd: float
    status: str
    latency_ms: int | None = None

    model_config = {"from_attributes": True}


class PaginatedLogs(BaseModel):
    logs: list[UsageLogOut]
    total: int
    page: int
    per_page: int
