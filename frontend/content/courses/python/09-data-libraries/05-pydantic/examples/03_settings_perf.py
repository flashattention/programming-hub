"""예제 3: pydantic-settings와 일괄 검증·model_construct를 확인합니다."""

from __future__ import annotations

import os

from pydantic import BaseModel, Field, SecretStr, TypeAdapter, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_DB_", extra="ignore")

    url: str = "sqlite:///./shop.db"
    pool_size: int = Field(default=5, ge=1, le=50)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_", env_nested_delimiter="__", extra="ignore")

    api_url: str = "http://127.0.0.1:8000"
    timeout: float = Field(default=5.0, gt=0)
    debug: bool = False
    token: SecretStr | None = None
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)


os.environ.update(
    {
        "SHOP_TIMEOUT": "2.5",
        "SHOP_DEBUG": "true",
        "SHOP_TOKEN": "secret-token",
        "SHOP_DB__POOL_SIZE": "10",
    }
)
settings = Settings()
print("timeout:", settings.timeout)
print("debug:", settings.debug)
print("db.pool_size:", settings.db.pool_size)
print("token repr:", settings.token)
print("dump:", settings.model_dump(mode="json"))

os.environ["SHOP_TIMEOUT"] = "0"
try:
    Settings()
except ValidationError as exc:
    print("\n설정 오류:", exc.errors()[0]["loc"], exc.errors()[0]["msg"])
finally:
    os.environ["SHOP_TIMEOUT"] = "2.5"


class Item(BaseModel):
    sku: str = Field(min_length=3)
    qty: int = Field(gt=0)


rows = [{"sku": f"HB-{i}", "qty": i} for i in range(1, 5)]
items = TypeAdapter(list[Item]).validate_python(rows)
print("\n일괄 검증:", len(items), "건")

unchecked = Item.model_construct(sku="X", qty=-1)
print("model_construct(검증 생략):", unchecked.sku, unchecked.qty)
try:
    Item(sku="X", qty=-1)
except ValidationError as exc:
    print("일반 생성은 검증:", exc.error_count(), "건")
