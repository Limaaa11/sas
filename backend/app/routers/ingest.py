from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.dependencies import get_db
from app.models.database import ApiKey
from app.schemas.usage import UsageLogIngestRequest, UsageLogIngestResponse
from app.services.alert_evaluator import evaluate_project_alerts
from app.services.cost_calculator import calculate_cost
from app.services.ingestor import UsageLogIngestor
from app.services.rate_limiter import check_ingest_rate_limit
from app.utils.logger import get_logger
from app.utils.security import decrypt_value, hash_api_key, verify_signature

router = APIRouter(prefix="/v1", tags=["ingest"])
logger = get_logger(__name__)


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


async def _verify_signature_if_configured(request: Request, db_key: ApiKey, settings: Settings) -> None:
    """Keys created before HMAC signing existed have no key_secret_encrypted
    and are grandfathered through unsigned -- retroactively requiring a
    signature they were never issued would break every integration made
    before this shipped. Keys created after it always carry a secret, so
    for them a signature is mandatory, not just checked-if-present.
    """
    if db_key.key_secret_encrypted is None:
        return

    signature = request.headers.get("X-Signature")
    if not signature:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-Signature header")

    raw_body: dict = await request.json()
    signable = {k: v for k, v in raw_body.items() if k != "api_key"}
    secret = decrypt_value(db_key.key_secret_encrypted, settings)

    if not verify_signature(signable, signature, secret):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")


@router.post("/ingest", response_model=UsageLogIngestResponse, status_code=status.HTTP_202_ACCEPTED)
async def ingest(
    request: Request,
    payload: UsageLogIngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UsageLogIngestResponse:
    """Receives a usage log emitted by the SDK, calculates cost, and queues
    persistence as a background task so the response returns immediately.
    """
    db_key = await _resolve_api_key(payload.api_key, db)
    await _verify_signature_if_configured(request, db_key, settings)

    # Keyed by the *verified* key id, not a header -- there's no
    # Authorization value here for a caller to vary to dodge the bucket.
    within_limit = await check_ingest_rate_limit(str(db_key.id), settings.ingest_rate_limit)
    if not within_limit:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")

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
