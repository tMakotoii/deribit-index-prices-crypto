from pydantic import AnyHttpUrl, Field, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Read process configuration once at each composition root."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    postgres_user: str = "prices"
    postgres_password: SecretStr = SecretStr("prices")
    postgres_db: str = "prices"
    postgres_host: str = "db"
    postgres_port: int = Field(5432, ge=1, le=65535)
    redis_url: RedisDsn = RedisDsn("redis://redis:6379/0")
    deribit_base_url: AnyHttpUrl = AnyHttpUrl("https://www.deribit.com/api/v2")
    http_timeout: float = Field(8, gt=0, le=30)

    @property
    def database_url(self) -> URL:
        """Build a driver URL while preserving special characters in credentials."""
        return URL.create("postgresql+asyncpg", self.postgres_user,
                          self.postgres_password.get_secret_value(), self.postgres_host,
                          self.postgres_port, self.postgres_db)
