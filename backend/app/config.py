"""
Application configuration loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings, loaded from environment or .env file."""

    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/capstone_matcher"

    # Connection pool
    db_min_pool_size: int = 5
    db_max_pool_size: int = 20

    # AWS Cognito
    cognito_region: str = "ap-southeast-1"
    cognito_user_pool_id: str = ""
    cognito_app_client_id: str = ""

    # App
    environment: str = "development"
    cors_origins: str = "http://localhost:5173"

    # Business rules
    max_lobby_members: int = 5
    track_change_cooldown_seconds: int = 180  # 3 minutes
    inactive_host_threshold_hours: int = 48

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    @property
    def cognito_jwks_url(self) -> str:
        return (
            f"https://cognito-idp.{self.cognito_region}.amazonaws.com/"
            f"{self.cognito_user_pool_id}/.well-known/jwks.json"
        )

    @property
    def cognito_issuer(self) -> str:
        return (
            f"https://cognito-idp.{self.cognito_region}.amazonaws.com/"
            f"{self.cognito_user_pool_id}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
