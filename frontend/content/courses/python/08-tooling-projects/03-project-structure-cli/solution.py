"""정답: 설정 모델과 CLI 파서."""

from __future__ import annotations

import argparse
import os

from pydantic import Field, SecretStr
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
    retries: int = Field(default=3, ge=0, le=10)
    token: SecretStr | None = None
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)


def load_settings(env: dict[str, str]) -> Settings:
    previous = {key: os.environ.get(key) for key in env}
    try:
        os.environ.update(env)
        return Settings()
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="order-tools", description="주문 도구")
    parser.add_argument("--verbose", action="store_true", help="자세한 로그")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="주문 추가")
    add.add_argument("sku", help="상품 코드")
    add.add_argument("--qty", type=int, default=1, help="수량")
    add.add_argument("--currency", choices=["KRW", "USD"], default="KRW")

    report = sub.add_parser("report", help="매출 리포트")
    report.add_argument("--region", default="all")
    report.add_argument("--format", choices=["json", "csv"], default="json")
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    from pydantic import ValidationError

    try:
        settings = load_settings(
            {
                "SHOP_TIMEOUT": "2.5",
                "SHOP_DEBUG": "true",
                "SHOP_RETRIES": "4",
                "SHOP_TOKEN": "abc123",
                "SHOP_DB__POOL_SIZE": "10",
                "SHOP_UNKNOWN": "ignored",
            }
        )
        assert isinstance(settings.timeout, float) and settings.timeout == 2.5, "환경 변수 timeout을 float로 읽어야 합니다"
        assert settings.debug is True, "SHOP_DEBUG=true를 bool로 읽어야 합니다"
        assert settings.retries == 4, "SHOP_RETRIES를 읽어야 합니다"
        assert settings.db.pool_size == 10, "중첩 설정 SHOP_DB__POOL_SIZE를 읽어야 합니다"
        assert settings.token is not None, "SHOP_TOKEN을 읽어야 합니다"
        assert settings.token.get_secret_value() == "abc123", "SecretStr 값을 확인하세요"

        try:
            load_settings({"SHOP_TIMEOUT": "0"})
        except ValidationError:
            pass
        else:
            raise AssertionError("timeout은 0보다 커야 합니다")
        try:
            load_settings({"SHOP_RETRIES": "11"})
        except ValidationError:
            pass
        else:
            raise AssertionError("retries는 10 이하여야 합니다")

        args = parse_args(["add", "HB-1", "--qty", "3", "--currency", "USD"])
        assert args.command == "add", "하위 명령을 command에 저장해야 합니다"
        assert args.sku == "HB-1", "위치 인자 sku를 읽어야 합니다"
        assert args.qty == 3 and isinstance(args.qty, int), "--qty는 int여야 합니다"
        assert args.currency == "USD", "--currency를 읽어야 합니다"

        report = parse_args(["report"])
        assert report.command == "report" and report.region == "all", "report 기본값을 확인하세요"
        assert report.format == "json", "format 기본값은 json입니다"

        try:
            parse_args(["add", "HB-1", "--qty", "abc"])
        except SystemExit:
            pass
        else:
            raise AssertionError("잘못된 qty는 SystemExit이어야 합니다")
        try:
            parse_args([])
        except SystemExit:
            pass
        else:
            raise AssertionError("하위 명령이 없으면 SystemExit이어야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
