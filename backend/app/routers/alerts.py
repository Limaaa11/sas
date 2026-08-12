import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.dependencies import get_db
from app.models.database import Alert
from app.routers.projects import _get_owned_project
from app.schemas.alert import AlertCreate, AlertOut, AlertUpdate
from app.services.alerts import AlertDispatcher
from app.utils.logger import get_logger
from app.utils.security import decrypt_config, encrypt_config, get_current_user_id

router = APIRouter(prefix="/v1", tags=["alerts"])
logger = get_logger(__name__)


async def _get_owned_alert(db: AsyncSession, project_id: uuid.UUID, alert_id: uuid.UUID) -> Alert:
    result = await db.execute(select(Alert).where(Alert.id == alert_id, Alert.project_id == project_id))
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    return alert


@router.post("/projects/{project_id}/alerts", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
async def create_alert(
    project_id: uuid.UUID,
    payload: AlertCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Alert:
    await _get_owned_project(db, project_id, user_id)
    alert = Alert(
        project_id=project_id,
        name=payload.name,
        type=payload.type,
        threshold_usd=payload.threshold_usd,
        channel=payload.channel,
        # webhook URLs / bot tokens live here -- never store them plaintext.
        config=encrypt_config(payload.config, settings),
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    logger.info("alert_created", alert_id=str(alert.id), project_id=str(project_id))
    return alert


@router.get("/projects/{project_id}/alerts", response_model=list[AlertOut])
async def list_alerts(
    project_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[Alert]:
    await _get_owned_project(db, project_id, user_id)
    result = await db.execute(select(Alert).where(Alert.project_id == project_id))
    return list(result.scalars().all())


@router.patch("/projects/{project_id}/alerts/{alert_id}", response_model=AlertOut)
async def update_alert(
    project_id: uuid.UUID,
    alert_id: uuid.UUID,
    payload: AlertUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Alert:
    await _get_owned_project(db, project_id, user_id)
    alert = await _get_owned_alert(db, project_id, alert_id)

    if payload.name is not None:
        alert.name = payload.name
    if payload.threshold_usd is not None:
        alert.threshold_usd = payload.threshold_usd
    if payload.is_active is not None:
        alert.is_active = payload.is_active
    if payload.config is not None:
        alert.config = encrypt_config(payload.config, settings)

    await db.commit()
    await db.refresh(alert)
    return alert


@router.delete("/projects/{project_id}/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    project_id: uuid.UUID,
    alert_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    await _get_owned_project(db, project_id, user_id)
    alert = await _get_owned_alert(db, project_id, alert_id)
    await db.delete(alert)
    await db.commit()
    logger.info("alert_deleted", alert_id=str(alert_id), project_id=str(project_id))


@router.post("/projects/{project_id}/alerts/{alert_id}/test")
async def test_alert(
    project_id: uuid.UUID,
    alert_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    project = await _get_owned_project(db, project_id, user_id)
    alert = await _get_owned_alert(db, project_id, alert_id)

    dispatcher = AlertDispatcher()
    rule = {"channel": alert.channel, **decrypt_config(alert.config or {}, settings)}
    project_data = {
        "name": project.name,
        "current_spend": float(alert.threshold_usd),
        "budget": float(project.monthly_budget_usd),
    }

    success = await dispatcher.dispatch_alert(rule, project_data)
    return {"status": "sent" if success else "failed"}
