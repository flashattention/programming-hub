"""과제: 설정 모델과 CLI 파서를 완성하세요.

구현할 것
1) Settings / DatabaseSettings
   - DatabaseSettings: env_prefix="SHOP_DB_", extra="ignore"
     url(str, 기본 "sqlite:///./shop.db"), pool_size(int, 1~50, 기본 5)
   - Settings: env_prefix="SHOP_", env_nested_delimiter="__", extra="ignore"
     api_url(str, 기본 "http://127.0.0.1:8000")
     timeout(float, 0보다 큼, 기본 5.0)
     debug(bool, 기본 False)
     retries(int, 0~10, 기본 3)
     token(SecretStr | None, 기본 None)
     db(DatabaseSettings, default_factory)
2) load_settings(env) -> Settings
   - env의 키를 임시로 os.environ에 넣고 Settings()를 만든 뒤 복원
   - 예: {"SHOP_TIMEOUT": "2.5", "SHOP_DB__POOL_SIZE": "10"}
3) build_parser() -> argparse.ArgumentParser
   - 전역 --verbose
   - add: sku(위치), --qty(int, 기본 1), --currency(선택: KRW/USD, 기본 KRW)
   - report: --region(기본 all), --format(선택: json/csv, 기본 json)
   - 하위 명령은 필수(dest="command")
4) parse_args(argv) -> argparse.Namespace
   - build_parser().parse_args(argv)

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import argparse
import os

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_DB_", extra="ignore")

    # TODO: url과 pool_size를 정의하세요.
    url: str = "sqlite:///./shop.db"
    pool_size: int = 5


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_", env_nested_delimiter="__", extra="ignore")

    # TODO: 필드와 제약을 정의하세요.
    api_url: str = "http://127.0.0.1:8000"
    timeout: float = 5.0
    debug: bool = False
    retries: int = 3
    token: SecretStr | None = None
    db: DatabaseSettings = Field(default_factory=DatabaseSettings)


def load_settings(env: dict[str, str]) -> Settings:
    # TODO: env를 임시로 적용하고 Settings()를 만든 뒤 원래대로 복원하세요.
    return Settings()


def build_parser() -> argparse.ArgumentParser:
    # TODO: 하위 명령 add와 report를 구성하세요.
    return argparse.ArgumentParser(prog="order-tools")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    # TODO: build_parser().parse_args(argv)를 반환하세요.
    return argparse.Namespace(command=None, verbose=False)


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
