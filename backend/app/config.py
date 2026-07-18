"""Application configuration.

Every tunable value is read from the environment (see ``.env.example``) so that
nothing sensitive is hardcoded and each deploy target (dev/staging/prod) is
isolated. Settings are loaded once and cached via :func:`get_settings`.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed view over the process environment.

    Interacts with essentially every module: the database layer reads
    ``database_url``, auth reads the JWT/token settings, and the pluggable
    storage/moderation/email services read their ``*_backend`` selectors.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core
    env: str = "dev"
    secret_key: str = "dev-insecure-secret-change-me"
    access_token_ttl_minutes: int = 30
    refresh_token_ttl_days: int = 30

    # Database / cache
    database_url: str = "sqlite:///./postwrkt.db"
    redis_url: str = ""

    # Web / CORS
    # Comma-separated list of allowed browser origins for the API, or "*" for any.
    # The deployed web frontend runs on a different origin, so it needs this.
    cors_origins: str = "*"

    # Object storage
    storage_backend: str = "local"  # local | s3
    media_root: str = "./media"
    cdn_base_url: str = ""

    # Moderation / email
    moderation_backend: str = "stub"  # stub | rekognition
    email_backend: str = "console"  # console | ses | resend | postmark

    # Policy
    min_age: int = 17
    max_login_failures: int = 5
    login_lockout_minutes: int = 15


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide cached settings instance."""
    return Settings()
