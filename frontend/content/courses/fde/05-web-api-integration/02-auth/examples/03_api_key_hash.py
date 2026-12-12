"""예제 3: API 키를 해시로 저장하고 상수 시간 비교로 검증하기

- 서버에는 원문 키를 저장하지 않는다. prefix + SHA-256 해시만 저장한다.
- 비교는 hmac.compare_digest 로 타이밍 공격을 줄인다.
- 실제 서비스에서는 키마다 스코프·만료·마지막 사용 시각을 함께 저장한다.
"""

import hashlib
import hmac
import secrets

raw_key = "hb_live_" + secrets.token_urlsafe(24)
prefix = raw_key[:12]
key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

print("발급 키(이 화면에서 한 번만 표시):", raw_key)
print("저장할 레코드:", {"prefix": prefix, "hash": key_hash[:16] + "...", "scopes": ["orders:read"]})


def verify(candidate: str) -> bool:
    return hmac.compare_digest(key_hash, hashlib.sha256(candidate.encode()).hexdigest())


print("올바른 키:", verify(raw_key))
print("틀린 키:", verify(raw_key + "x"))
