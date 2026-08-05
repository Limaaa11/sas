from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    database_url: str

    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: str

    encryption_key: str
    cors_origins: str = "http://localhost:3000"

    redis_url: str = "redis://localhost:6379/0"

    resend_api_key: str = ""
    alert_from_email: str = "alerts@finops.app"

    sentry_dsn: str = ""

    ingest_rate_limit: str = "1000/hour"
    api_rate_limit: str = "100/minute"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
