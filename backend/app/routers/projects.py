import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.dependencies import get_db
from app.models.database import ApiKey, Organization, Project
from app.schemas.project import ApiKeyCreated, ApiKeyOut, ProjectCreate, ProjectOut, ProjectUpdate
from app.utils.logger import get_logger
from app.utils.security import encrypt_value, generate_api_key, generate_signing_secret, get_current_user_id

router = APIRouter(prefix="/v1", tags=["projects"])
logger = get_logger(__name__)


async def _get_or_create_organization(db: AsyncSession, user_id: str) -> Organization:
    result = await db.execute(select(Organization).where(Organization.owner_id == user_id))
    org = result.scalars().first()
    if org is None:
        org = Organization(owner_id=user_id, name="My Organization")
        db.add(org)
        await db.commit()
        await db.refresh(org)
    return org


async def _get_owned_project(db: AsyncSession, project_id: uuid.UUID, user_id: str) -> Project:
    result = await db.execute(
        select(Project).join(Organization).where(Project.id == project_id, Organization.owner_id == user_id)
    )
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Project:
    org = await _get_or_create_organization(db, user_id)
    project = Project(organization_id=org.id, name=payload.name, monthly_budget_usd=payload.monthly_budget_usd)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    logger.info("project_created", project_id=str(project.id), user_id=user_id)
    return project


@router.get("/projects", response_model=list[ProjectOut])
async def list_projects(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[Project]:
    result = await db.execute(
        select(Project)
        .join(Organization)
        .where(Organization.owner_id == user_id, Project.archived_at.is_(None))
        .order_by(Project.created_at.desc())
    )
    return list(result.scalars().all())


@router.patch("/projects/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Project:
    project = await _get_owned_project(db, project_id, user_id)
    if payload.name is not None:
        project.name = payload.name
    if payload.monthly_budget_usd is not None:
        project.monthly_budget_usd = payload.monthly_budget_usd
    await db.commit()
    await db.refresh(project)
    return project


@router.post("/projects/{project_id}/keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    project_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiKeyCreated:
    project = await _get_owned_project(db, project_id, user_id)

    full_key, key_prefix, key_hash = generate_api_key()
    signing_secret = generate_signing_secret()
    db_key = ApiKey(
        project_id=project.id,
        name="Default Key",
        key_prefix=key_prefix,
        key_hash=key_hash,
        key_secret_encrypted=encrypt_value(signing_secret, settings),
    )
    db.add(db_key)
    await db.commit()
    await db.refresh(db_key)

    logger.info("api_key_created", project_id=str(project.id), key_id=str(db_key.id), user_id=user_id)

    return ApiKeyCreated(
        id=str(db_key.id),
        key=full_key,
        hmac_secret=signing_secret,
        key_prefix=key_prefix,
        created_at=db_key.created_at,
    )


@router.get("/projects/{project_id}/keys", response_model=list[ApiKeyOut])
async def list_api_keys(
    project_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[ApiKey]:
    await _get_owned_project(db, project_id, user_id)
    result = await db.execute(select(ApiKey).where(ApiKey.project_id == project_id, ApiKey.revoked_at.is_(None)))
    return list(result.scalars().all())


@router.delete("/projects/{project_id}/keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    project_id: uuid.UUID,
    key_id: uuid.UUID,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    await _get_owned_project(db, project_id, user_id)
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id, ApiKey.project_id == project_id))
    db_key = result.scalar_one_or_none()
    if db_key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")

    from sqlalchemy import func

    db_key.revoked_at = func.now()
    db_key.is_active = False
    await db.commit()
    logger.info("api_key_revoked", key_id=str(key_id), user_id=user_id)
