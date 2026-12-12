"""예제 3: 설정 검증, SecretStr, 상관 ID가 있는 JSON 로그"""

import contextvars
import io
import json
import logging
import os

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HUB_", env_file=None, extra="ignore")

    environment: str = "development"
    database_url: str
    api_key: SecretStr
    request_timeout_seconds: float = Field(default=5.0, gt=0, le=60)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "request_id": request_id_var.get(),
            },
            ensure_ascii=False,
        )


def main() -> None:
    os.environ["HUB_DATABASE_URL"] = "sqlite:///demo.db"
    os.environ["HUB_API_KEY"] = "super-secret-key"
    os.environ["HUB_REQUEST_TIMEOUT_SECONDS"] = "3.5"

    settings = Settings()
    print("환경:", settings.environment)
    print("DB:", settings.database_url)
    print("비밀 값 repr:", settings.api_key)
    print("타임아웃:", settings.request_timeout_seconds)

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("hub.demo")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    token = request_id_var.set("req-42")
    try:
        logger.info("주문 생성 완료 order_id=ORD-001")
    finally:
        request_id_var.reset(token)

    line = stream.getvalue().strip()
    print("로그:", line)
    payload = json.loads(line)
    assert payload["request_id"] == "req-42"
    assert "super-secret-key" not in stream.getvalue()
    assert settings.api_key.get_secret_value() == "super-secret-key"


if __name__ == "__main__":
    main()
