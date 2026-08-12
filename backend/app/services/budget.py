"""Month-to-date spend, shared by the usage summary and the alert evaluator.

`projects.monthly_budget_usd` is a *calendar-month* budget, so any
"% of budget used" figure has to be measured against spend since the 1st --
not against whatever arbitrary window the dashboard happens to be showing.
Keeping this in one place is what stops those two from drifting apart.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import UsageLog


def current_month_start(now: datetime | None = None) -> datetime:
    """First instant of the current UTC calendar month."""
    now = now or datetime.now(UTC)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def month_to_date_cost(db: AsyncSession, project_id: uuid.UUID | str) -> float:
    """Total USD spent by a project since the 1st of the current month."""
    result = await db.execute(
        select(func.coalesce(func.sum(UsageLog.cost_usd), 0)).where(
            UsageLog.project_id == project_id,
            UsageLog.timestamp >= current_month_start(),
        )
    )
    return float(result.scalar_one())
