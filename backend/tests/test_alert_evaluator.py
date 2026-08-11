"""Alert evaluation: the path that turns a budget rule into a notification.

Until this existed, AlertDispatcher was only reachable from the manual
/alerts/{id}/test endpoint, so budget alerts never actually fired.
"""

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select

from app.models.database import Alert, AlertHistory, Organization, Project, UsageLog
from app.services.budget import current_month_start, month_to_date_cost
from tests.conftest import TEST_USER_ID


async def _make_project(db_session, budget: float = 100.0) -> Project:
    org = Organization(owner_id=uuid.UUID(TEST_USER_ID), name="Org")
    db_session.add(org)
    await db_session.flush()

    project = Project(organization_id=org.id, name="My App", monthly_budget_usd=budget)
    db_session.add(project)
    await db_session.commit()
    return project


async def _add_usage(db_session, project: Project, cost: float, when: datetime | None = None) -> None:
    db_session.add(
        UsageLog(
            project_id=project.id,
            provider="openai",
            model="gpt-4o",
            tokens_input=100,
            tokens_output=50,
            cost_usd=cost,
            timestamp=when or datetime.now(UTC),
        )
    )
    await db_session.commit()


async def _add_alert(db_session, project: Project, threshold: float, channel: str = "discord") -> Alert:
    alert = Alert(
        project_id=project.id,
        name="Budget alert",
        type="budget_limit",
        threshold_usd=threshold,
        channel=channel,
        config={"webhook_url": "https://discord.com/api/webhooks/fake"},
        is_active=True,
    )
    db_session.add(alert)
    await db_session.commit()
    return alert


# ---------------------------------------------------------------------------
# month-to-date spend
# ---------------------------------------------------------------------------


def test_current_month_start_is_first_of_month_at_midnight():
    start = current_month_start(datetime(2026, 8, 10, 17, 45, 12, tzinfo=UTC))
    assert start == datetime(2026, 8, 1, 0, 0, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_month_to_date_excludes_last_month(db_session):
    project = await _make_project(db_session)
    await _add_usage(db_session, project, 30.0)
    # Dated just before this month began -- must not count toward the budget.
    await _add_usage(db_session, project, 999.0, when=current_month_start() - timedelta(seconds=1))

    assert await month_to_date_cost(db_session, project.id) == pytest.approx(30.0)


# ---------------------------------------------------------------------------
# alert firing
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_alert_fires_once_threshold_crossed(db_session):
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    alert = await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 75.0)

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=True)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

        dispatcher.dispatch_alert.assert_awaited_once()
        rule, project_data = dispatcher.dispatch_alert.await_args.args
        assert rule["channel"] == "discord"
        assert project_data["current_spend"] == pytest.approx(75.0)
        assert project_data["budget"] == pytest.approx(100.0)

    history = (await db_session.execute(select(AlertHistory).where(AlertHistory.alert_id == alert.id))).scalars().all()
    assert len(history) == 1
    assert history[0].delivery_status == "sent"


@pytest.mark.asyncio
async def test_alert_does_not_fire_below_threshold(db_session):
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 10.0)

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=True)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

        dispatcher.dispatch_alert.assert_not_awaited()


@pytest.mark.asyncio
async def test_alert_debounced_within_the_hour(db_session):
    """A project parked above its threshold must not notify on every call."""
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    alert = await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 75.0)

    db_session.add(
        AlertHistory(
            alert_id=alert.id,
            triggered_at=datetime.now(UTC) - timedelta(minutes=5),
            value_usd=70.0,
            delivery_status="sent",
        )
    )
    await db_session.commit()

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=True)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

        dispatcher.dispatch_alert.assert_not_awaited()


@pytest.mark.asyncio
async def test_alert_fires_again_after_debounce_window(db_session):
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    alert = await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 75.0)

    db_session.add(
        AlertHistory(
            alert_id=alert.id,
            triggered_at=datetime.now(UTC) - timedelta(hours=2),
            value_usd=60.0,
            delivery_status="sent",
        )
    )
    await db_session.commit()

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=True)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

        dispatcher.dispatch_alert.assert_awaited_once()


@pytest.mark.asyncio
async def test_inactive_alert_never_fires(db_session):
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    alert = await _add_alert(db_session, project, threshold=50.0)
    alert.is_active = False
    await db_session.commit()
    await _add_usage(db_session, project, 75.0)

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=True)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

        dispatcher.dispatch_alert.assert_not_awaited()


@pytest.mark.asyncio
async def test_failed_delivery_is_recorded_as_failed(db_session):
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    alert = await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 75.0)

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(return_value=False)
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)

    history = (await db_session.execute(select(AlertHistory).where(AlertHistory.alert_id == alert.id))).scalars().one()
    assert history.delivery_status == "failed"


@pytest.mark.asyncio
async def test_evaluation_never_raises_into_the_ingest_path(db_session):
    """A broken alert rule must not fail the usage write that triggered it."""
    from app.services.alert_evaluator import evaluate_project_alerts

    project = await _make_project(db_session, budget=100.0)
    await _add_alert(db_session, project, threshold=50.0)
    await _add_usage(db_session, project, 75.0)

    with patch("app.services.alert_evaluator.AlertDispatcher") as dispatcher_cls:
        dispatcher = dispatcher_cls.return_value
        dispatcher.dispatch_alert = AsyncMock(side_effect=RuntimeError("channel exploded"))
        dispatcher.aclose = AsyncMock()

        await evaluate_project_alerts(db_session, project.id)  # must not raise
