"""Settings come from environment variables or a local .env file (never committed)."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    SECRET_KEY: str = ""
    DATABASE_URL: str = ""
    TOKEN_MINUTES: int = 720
    REMEMBER_DAYS: int = 3
    BCRYPT_ROUNDS: int = 12
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    MAIL_FROM_NAME: str = "Park Keys"
    DEMO_MODE: bool = False
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = ""
    ADMIN_EMAIL: str = "admin@parkkeys.local"
    SEED_ROUTES: bool = True
    CORS_ORIGINS: str = "*"

    @field_validator("DATABASE_URL")
    @classmethod
    def _driver(cls, v: str) -> str:
        """Hosting sites hand out postgres:// or postgresql://. We use the psycopg 3 driver."""
        v = v.strip()
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @field_validator("SMTP_PASS")
    @classmethod
    def _nospaces(cls, v: str) -> str:
        return v.replace(" ", "")  # Gmail shows app passwords with spaces

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
