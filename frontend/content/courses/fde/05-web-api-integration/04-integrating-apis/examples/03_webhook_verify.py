"""예제 3: 웹훅 서명 검증

서명은 원문 바이트로 계산한다. JSON을 다시 직렬화하면 공백·키 순서가
달라져 서명이 맞지 않을 수 있다.
"""

import hashlib
import hmac
import json
import time

SECRET = b"webhook-secret-from-vault"


def sign(raw_body: bytes, timestamp: str) -> str:
    return hmac.new(SECRET, timestamp.encode() + b"." + raw_body, hashlib.sha256).hexdigest()


def verify(raw_body: bytes, timestamp: str, signature: str, max_age: int = 300) -> bool:
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts) > max_age:
        return False
    expected = sign(raw_body, timestamp)
    return hmac.compare_digest(expected, signature)


payload = {"event_id": "evt-1", "type": "shipment.delivered", "shipment_id": 7001}
raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
ts = str(int(time.time()))
sig = sign(raw, ts)

print("valid:", verify(raw, ts, sig))
print("tampered:", verify(raw.replace(b"7001", b"7002"), ts, sig))
print("old:", verify(raw, str(int(time.time()) - 1000), sig))
