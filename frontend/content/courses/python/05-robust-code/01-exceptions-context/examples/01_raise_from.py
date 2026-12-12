"""예제 1: 도메인 예외와 raise from"""

import json


class ConfigError(Exception):
    """설정 로딩 실패"""


def load_config(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError as e:
        raise ConfigError(f"설정 파일이 없습니다: {path}") from e
    except json.JSONDecodeError as e:
        raise ConfigError(f"설정 형식이 잘못됐습니다: {path}") from e


for path in ("missing.json", "bad.json"):
    try:
        load_config(path)
    except ConfigError as e:
        print(type(e).__name__, "|", e)
        print("  cause:", type(e.__cause__).__name__ if e.__cause__ else None)
