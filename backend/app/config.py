from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database (MySQL)
    DATABASE_URL: str = "mysql+aiomysql://root@127.0.0.1:3306/leadforge"
    SYNC_DATABASE_URL: str = "mysql+pymysql://root@127.0.0.1:3306/leadforge"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT
    SECRET_KEY: str = "change-me-to-a-random-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # OpenAI
    OPENAI_API_KEY: Optional[str] = None

    # Anthropic
    ANTHROPIC_API_KEY: Optional[str] = None

    # SMTP
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: str = "noreply@leadforge.ai"
    SMTP_USE_TLS: bool = False

    # Search APIs (optional — enables real Google search for leads)
    # Get free key at https://serpapi.com (100 searches/month free)
    SERPAPI_API_KEY: Optional[str] = None
    # Google Custom Search JSON API (100 queries/day free)
    # Setup: https://developers.google.com/custom-search/v1/overview
    GOOGLE_CSE_KEY: Optional[str] = None
    GOOGLE_CSE_ID: Optional[str] = None

    # SendGrid
    SENDGRID_API_KEY: Optional[str] = None

    # App
    APP_NAME: str = "LeadForge AI"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    DEBUG: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
