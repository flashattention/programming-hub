"""예제 2: pydantic-settings로 환경 변수를 검증합니다."""

from __future__ import annotations

import os

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_DB_", extra="ignore")

    url: str = "sqlite:///./shop.db"
    pool_size: int = Field(default=5, ge=1, le=50)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SHOP_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    api_url: str = "http://127.0.0.1:8000"
    timeout: float = Field(default=5.0, gt=0)
    debug: bool = False
    token: SecretStr | None = None
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)


os.environ.update(
    {
        "SHOP_TIMEOUT": "2.5",
        "SHOP_DEBUG": "true",
        "SHOP_TOKEN": "s3cret-value",
        "SHOP_DB__POOL_SIZE": "10",
    }
)

settings = Settings()
print("timeout:", settings.timeout, type(settings.timeout).__name__)
print("debug:", settings.debug, type(settings.debug).__name__)
print("db.pool_size:", settings.db.pool_size)
print("token repr:", settings.token)
print("token 실제 값 길이:", len(settings.token.get_secret_value()) if settings.token else 0)
print("직렬화:", settings.model_dump(mode="json"))

os.environ["SHOP_TIMEOUT"] = "0"
try:
    Settings()
except ValidationError as exc:
    first = exc.errors()[0]
    print("\n검증 실패:", first["loc"], first["msg"])
finally:
    os.environ["SHOP_TIMEOUT"] = "2.5"
