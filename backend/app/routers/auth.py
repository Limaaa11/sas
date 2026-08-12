from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models.database import ApiKey, Organization, Project, UsageLog, User
from app.utils.security import get_current_user_id

router = APIRouter(prefix="/v1", tags=["auth"])


@router.get("/me")
async def get_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        return {"id": user_id}
    return {"id": str(user.id), "email": user.email, "email_verified": user.email_verified}


@router.get("/privacy/export-my-data")
async def export_my_data(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """LGPD Art. 18 / GDPR Art. 15 — full data export for the authenticated user."""
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()

    orgs_result = await db.execute(select(Organization).where(Organization.owner_id == user_id))
    orgs = list(orgs_result.scalars().all())
    org_ids = [org.id for org in orgs]

    projects_result = await db.execute(select(Project).where(Project.organization_id.in_(org_ids)))
    projects = list(projects_result.scalars().all())
    project_ids = [p.id for p in projects]

    logs_result = await db.execute(select(UsageLog).where(UsageLog.project_id.in_(project_ids)).limit(10000))
    logs = list(logs_result.scalars().all())

    return {
        "user": {"id": str(user.id), "email": user.email} if user else {"id": user_id},
        "organizations": [{"id": str(o.id), "name": o.name} for o in orgs],
        "projects": [{"id": str(p.id), "name": p.name, "budget": float(p.monthly_budget_usd)} for p in projects],
        "usage_logs_count": len(logs),
        "exported_at": datetime.now(UTC).isoformat(),
    }


@router.delete("/privacy/delete-account")
async def delete_account(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """LGPD Art. 18 — soft-delete: anonymize now, hard-delete via cron after 30 days."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        return {"status": "not_found"}

    # deleted_at alone only stops *new* dashboard sessions (see
    # get_current_user_id) -- it says nothing about API keys already issued,
    # and /v1/ingest authenticates by key hash, not by session. Without this,
    # a "deleted" account's SDK integrations kept ingesting usage
    # indefinitely.
    owned_projects = select(Project.id).join(Organization).where(Organization.owner_id == user_id)
    await db.execute(
        update(ApiKey)
        .where(ApiKey.project_id.in_(owned_projects), ApiKey.revoked_at.is_(None))
        .values(is_active=False, revoked_at=func.now())
    )

    user.deleted_at = datetime.now(UTC)
    user.email = f"deleted_{user.id}@deleted.local"
    await db.commit()

    return {"status": "Account deleted. Data purged in 30 days."}
