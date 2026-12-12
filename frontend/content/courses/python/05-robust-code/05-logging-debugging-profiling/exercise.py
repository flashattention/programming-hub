"""과제: 구조화 로거를 완성하세요.

1) redact(text)
   - password·token·authorization·card_number 중 하나라도 포함(대소문자 무시)하면 "[REDACTED]"
   - 아니면 원문 반환

2) JsonFormatter(logging.Formatter).format(record) -> str
   - JSON 문자열: level, logger, message(redact 적용)
   - extra의 order_id·request_id·duration_ms가 있으면 포함
   - record.exc_info가 있으면 exception 필드에 트레이스백 문자열 포함
   - ensure_ascii=False

3) setup_logger(name, stream) -> logging.Logger
   - 레벨 INFO, propagate False, StreamHandler(stream) 하나
   - 핸들러 포매터는 JsonFormatter

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import io
import json
import logging

SENSITIVE = ("password", "token", "authorization", "card_number")


def redact(text: str) -> str:
    # TODO
    return text


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # TODO
        return "{}"


def setup_logger(name: str, stream: io.StringIO) -> logging.Logger:
    # TODO
    logger = logging.getLogger(name)
    return logger


if __name__ == "__main__":
    try:
        assert redact("password=secret") == "[REDACTED]"
        assert redact("Authorization: Bearer x") == "[REDACTED]"
        assert redact("order_id=HB-1") == "order_id=HB-1"

        stream = io.StringIO()
        logger = setup_logger("test.structured", stream)
        assert logger.propagate is False
        assert logger.level == logging.INFO
        assert len(logger.handlers) == 1
        assert isinstance(logger.handlers[0].formatter, JsonFormatter)

        logger.info(
            "order_placed",
            extra={"order_id": "HB-1", "request_id": "req-1", "duration_ms": 12},
        )
        logger.warning("password=secret")

        try:
            1 / 0
        except ZeroDivisionError:
            logger.exception("boom")

        lines = stream.getvalue().splitlines()
        assert len(lines) == 3, lines
        first = json.loads(lines[0])
        assert first == {
            "level": "INFO",
            "logger": "test.structured",
            "message": "order_placed",
            "order_id": "HB-1",
            "request_id": "req-1",
            "duration_ms": 12,
        }, first
        second = json.loads(lines[1])
        assert second["message"] == "[REDACTED]"
        third = json.loads(lines[2])
        assert "ZeroDivisionError" in third["exception"]
        assert "Traceback" in third["exception"]

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
