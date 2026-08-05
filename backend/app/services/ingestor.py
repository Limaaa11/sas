from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import ApiKey, UsageLog
from app.schemas.usage import UsageLogIngestRequest
from app.services.cost_calculator import calculate_cost
from app.utils.logger import get_logger

logger = get_logger(__name__)


class UsageLogIngestor:
    """Persists a validated usage log to the database.

    Designed to run inside a FastAPI BackgroundTask so the /v1/ingest
    endpoint can return 202 immediately without waiting on the DB write.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def ingest(self, project_id: str, api_key_id: str, request: UsageLogIngestRequest, cost_usd: float) -> None:
        log = UsageLog(
            project_id=project_id,
            api_key_id=api_key_id,
            provider=request.provider,
            model=request.model,
            tokens_input=request.input_tokens,
            tokens_output=request.output_tokens,
            cost_usd=cost_usd,
            latency_ms=request.latency_ms,
            status=request.status,
            error_code=request.error_code,
            request_id=request.request_id,
            timestamp=request.timestamp,
        )
        self.db.add(log)

        try:
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            logger.exception(
                "usage_log_persist_failed",
                project_id=project_id,
                model=request.model,
                request_id=request.request_id,
            )
            raise
        else:
            logger.info(
                "usage_log_persisted",
                project_id=project_id,
                model=request.model,
                provider=request.provider,
                cost_usd=cost_usd,
                request_id=request.request_id,
            )

    @staticmethod
    async def touch_last_used(db: AsyncSession, api_key: ApiKey) -> None:
        from sqlalchemy import func, update

        await db.execute(update(ApiKey).where(ApiKey.id == api_key.id).values(last_used_at=func.now()))
        await db.commit()
