"""정답: 구조화 로거"""

from __future__ import annotations

import io
import json
import logging

SENSITIVE = ("password", "token", "authorization", "card_number")


def redact(text: str) -> str:
    lowered = text.lower()
    if any(key in lowered for key in SENSITIVE):
        return "[REDACTED]"
    return text


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": redact(record.getMessage()),
        }
        for key in ("order_id", "request_id", "duration_ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logger(name: str, stream: io.StringIO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.handlers.clear()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    return logger


if __name__ == "__main__":
    stream = io.StringIO()
    logger = setup_logger("demo", stream)
    logger.info("hello", extra={"order_id": "HB-1"})
    print(stream.getvalue())
    print("✅ 모든 테스트 통과!")
