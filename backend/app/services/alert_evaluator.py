"""Evaluates a project's alert rules against its month-to-date spend.

Runs as a background task after each successful ingest, so a budget alert
fires within seconds of the call that crossed the threshold -- no scheduler
to deploy, and no duplicate firing across Fly machines (only the machine
that handled the ingest evaluates).

Delivery is debounced per rule via alert_history, so a project that sits
above its threshold sends one notification an hour, not one per API call.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.database import Alert, AlertHistory, Project
from app.services.alerts import AlertDispatcher
from app.services.budget import month_to_date_cost
from app.utils.logger import get_logger
from app.utils.security import decrypt_config

logger = get_logger(__name__)

DEBOUNCE_WINDOW = timedelta(hours=1)


async def _recently_triggered(db: AsyncSession, alert_id: str) -> bool:
    result = await db.execute(select(func.max(AlertHistory.triggered_at)).where(AlertHistory.alert_id == alert_id))
    last_triggered = result.scalar_one_or_none()
    if last_triggered is None:
        return False
    return datetime.now(UTC) - last_triggered < DEBOUNCE_WINDOW


async def evaluate_project_alerts(db: AsyncSession, project_id: str) -> None:
    """Fires any active budget_limit rule whose threshold the project has
    crossed this month. Never raises -- a failing alert must not take down
    the ingest path that triggered it.
    """
    try:
        alerts_result = await db.execute(select(Alert).where(Alert.project_id == project_id, Alert.is_active.is_(True)))
        alerts = list(alerts_result.scalars().all())
        if not alerts:
            return

        spend = await month_to_date_cost(db, project_id)

        project_result = await db.execute(select(Project).where(Project.id == project_id))
        project = project_result.scalar_one_or_none()
        if project is None:
            return

        dispatcher = AlertDispatcher()
        try:
            for alert in alerts:
                # 'anomaly' rules need a baseline model that doesn't exist yet;
                # they're stored but not evaluated.
                if alert.type != "budget_limit":
                    continue
                if spend < float(alert.threshold_usd):
                    continue
                if await _recently_triggered(db, alert.id):
                    logger.info("alert_debounced", alert_id=str(alert.id), project_id=str(project_id))
                    continue

                message = (
                    f"{project.name} reached ${spend:.2f} of its "
                    f"${float(project.monthly_budget_usd):.2f} monthly budget"
                )
                decrypted_config = decrypt_config(alert.config or {}, get_settings())
                delivered = await dispatcher.dispatch_alert(
                    {"channel": alert.channel, **decrypted_config},
                    {
                        "name": project.name,
                        "current_spend": spend,
                        "budget": float(project.monthly_budget_usd),
                    },
                )

                db.add(
                    AlertHistory(
                        alert_id=alert.id,
                        value_usd=spend,
                        message=message,
                        delivery_status="sent" if delivered else "failed",
                    )
                )
                await db.commit()

                logger.info(
                    "alert_triggered",
                    alert_id=str(alert.id),
                    project_id=str(project_id),
                    channel=alert.channel,
                    spend=spend,
                    threshold=float(alert.threshold_usd),
                    delivered=delivered,
                )
        finally:
            await dispatcher.aclose()

    except Exception:
        logger.exception("alert_evaluation_failed", project_id=str(project_id))
