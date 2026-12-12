"""예제 2: 구조화 JSON 로그와 민감정보 마스킹"""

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
        return json.dumps(payload, ensure_ascii=False)


stream = io.StringIO()
logger = logging.getLogger("app.structured")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(stream)
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)
logger.propagate = False

logger.info("order_placed", extra={"order_id": "HB-1", "request_id": "req-1", "duration_ms": 12})
logger.warning("password=secret 노출 시도")
logger.info("token=abc 로그")

for line in stream.getvalue().splitlines():
    data = json.loads(line)
    print(data["level"], data["message"], data.get("order_id", ""))
