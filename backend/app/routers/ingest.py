from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.dependencies import get_db
from app.models.database import ApiKey
from app.schemas.usage import UsageLogIngestRequest, UsageLogIngestResponse
from app.services.alert_evaluator import evaluate_project_alerts
from app.services.cost_calculator import calculate_cost
from app.services.ingestor import UsageLogIngestor
from app.utils.logger import get_logger
from app.utils.security import hash_api_key

router = APIRouter(prefix="/v1", tags=["ingest"])
logger = get_logger(__name__)

limiter = Limiter(key_func=lambda request: request.headers.get("Authorization", get_remote_address(request)))


async def _resolve_api_key(api_key: str, db: AsyncSession) -> ApiKey:
    key_hash = hash_api_key(api_key)
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.key_hash == key_hash,
            ApiKey.revoked_at.is_(None),
            ApiKey.is_active.is_(True),
        )
    )
    db_key = result.scalar_one_or_none()
    if db_key is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or revoked API key")
    return db_key


@router.post("/ingest", response_model=UsageLogIngestResponse, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(get_settings().ingest_rate_limit)
async def ingest(
    request: Request,
    payload: UsageLogIngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> UsageLogIngestResponse:
    """Receives a usage log emitted by the SDK, calculates cost, and queues
    persistence as a background task so the response returns immediately.
    """
    db_key = await _resolve_api_key(payload.api_key, db)

    cost_usd = calculate_cost(payload.model, payload.input_tokens, payload.output_tokens)

    ingestor = UsageLogIngestor(db)
    background_tasks.add_task(
        ingestor.ingest,
        project_id=str(db_key.project_id),
        api_key_id=str(db_key.id),
        request=payload,
        cost_usd=cost_usd,
    )
    background_tasks.add_task(ingestor.touch_last_used, db, db_key)
    # Runs after the write above, so the spend it evaluates includes this call.
    background_tasks.add_task(evaluate_project_alerts, db, str(db_key.project_id))

    logger.info(
        "ingest_accepted",
        project_id=str(db_key.project_id),
        model=payload.model,
        provider=payload.provider,
        cost_usd=cost_usd,
    )

    return UsageLogIngestResponse(
        status="queued",
        cost_usd=cost_usd,
        timestamp_processed=payload.timestamp,
    )
