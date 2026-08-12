import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models.database import UsageLog
from app.routers.projects import _get_owned_project
from app.schemas.usage import DailyCost, ModelCost, PaginatedLogs, ProviderCost, UsageLogOut, UsageSummary
from app.services.budget import month_to_date_cost
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/v1", tags=["usage"])


@router.get("/projects/{project_id}/usage", response_model=UsageSummary)
async def get_usage_summary(
    project_id: uuid.UUID,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UsageSummary:
    await _get_owned_project(db, project_id, user_id)

    to = to or datetime.now(UTC)
    from_ = from_ or (to - timedelta(days=30))

    base_filter = (UsageLog.project_id == project_id, UsageLog.timestamp >= from_, UsageLog.timestamp <= to)

    total_result = await db.execute(
        select(
            func.coalesce(func.sum(UsageLog.cost_usd), 0),
            func.coalesce(func.sum(UsageLog.tokens_input + UsageLog.tokens_output), 0),
        ).where(*base_filter)
    )
    total_cost, total_tokens = total_result.one()

    daily_result = await db.execute(
        select(func.date(UsageLog.timestamp).label("day"), func.sum(UsageLog.cost_usd))
        .where(*base_filter)
        .group_by("day")
        .order_by("day")
    )
    daily_costs = [DailyCost(date=str(day), cost=float(cost)) for day, cost in daily_result.all()]

    model_result = await db.execute(
        select(UsageLog.model, func.sum(UsageLog.cost_usd), func.sum(UsageLog.tokens_input + UsageLog.tokens_output))
        .where(*base_filter)
        .group_by(UsageLog.model)
        .order_by(func.sum(UsageLog.cost_usd).desc())
    )
    by_model = [ModelCost(model=m, cost=float(c), tokens=int(t)) for m, c, t in model_result.all()]

    provider_result = await db.execute(
        select(UsageLog.provider, func.sum(UsageLog.cost_usd)).where(*base_filter).group_by(UsageLog.provider)
    )
    provider_rows = provider_result.all()
    total_provider_cost = float(total_cost) or 1.0
    by_provider = [
        ProviderCost(provider=p, cost=float(c), percentage=round(float(c) / total_provider_cost * 100, 1))
        for p, c in provider_rows
    ]

    return UsageSummary(
        project_id=str(project_id),
        total_cost_usd=float(total_cost),
        month_to_date_cost_usd=await month_to_date_cost(db, project_id),
        total_tokens=int(total_tokens),
        daily_costs=daily_costs,
        by_model=by_model,
        by_provider=by_provider,
    )


@router.get("/projects/{project_id}/usage/logs", response_model=PaginatedLogs)
async def get_usage_logs(
    project_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=100, ge=1, le=1000),
    model: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> PaginatedLogs:
    await _get_owned_project(db, project_id, user_id)

    filters = [UsageLog.project_id == project_id]
    if model:
        filters.append(UsageLog.model == model)
    if status_filter:
        filters.append(UsageLog.status == status_filter)
    if from_:
        filters.append(UsageLog.timestamp >= from_)
    if to:
        filters.append(UsageLog.timestamp <= to)

    count_result = await db.execute(select(func.count()).select_from(UsageLog).where(*filters))
    total = count_result.scalar_one()

    result = await db.execute(
        select(UsageLog).where(*filters).order_by(UsageLog.timestamp.desc()).offset((page - 1) * limit).limit(limit)
    )
    logs = result.scalars().all()

    return PaginatedLogs(
        logs=[UsageLogOut.model_validate(log) for log in logs],
        total=total,
        page=page,
        per_page=limit,
    )
