from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    APP_NAME: str = "SentinelAML"
    APP_VERSION: str = "1.3.0"
    ENVIRONMENT: str = "development"
    
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/sentinel")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    
    SECRET_KEY: str = Field(default="dev-secret-change-in-production-min-32-chars")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    CORS_ORIGINS: list = ["http://localhost:5173", "https://sentinelaml.vercel.app"]
    
    MODEL_DIR: Path = Path(__file__).parent.parent / "models"
    MODEL_VERSION: str = "v1.3.0"
    LAST_RETRAINED: str = "2025-12-01"
    
    ALERT_THRESHOLD: float = 0.72
    HIGH_RISK_THRESHOLD: float = 0.85
    CRITICAL_RISK_THRESHOLD: float = 0.95
    
    DRIFT_MONITORED_FEATURES: list = [
        "amount_zscore_90d",
        "txn_velocity_1h",
        "txn_velocity_24h",
        "unique_counterparties_24h",
        "counterparty_risk_score",
        "channel_switching_score",
        "round_amount_flag",
        "device_fingerprint_change",
        "pep_sanctions_match",
        "location_anomaly_km",
    ]
    
    PSI_THRESHOLD_WARNING: float = 0.2
    PSI_THRESHOLD_CRITICAL: float = 0.3
    KS_PVALUE_THRESHOLD: float = 0.01
    
    NIBSS_WEBHOOK_SECRET: str = Field(default="")
    BVN_API_KEY: str = Field(default="")
    NIN_API_KEY: str = Field(default="")
    
    SENTRY_DSN: str = Field(default="")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()