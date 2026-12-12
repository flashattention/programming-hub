"""예제 1: JWT 를 만들고 서명·만료·대상·발급자를 검증하기

- HS256 대칭 키를 사용한다. 운영에서는 RS256/ES256 + JWKS 를 더 많이 쓴다.
- decode 만 하면 검증이 아니다. algorithms·audience·issuer 를 함께 넘긴다.
"""

import time

import jwt

SECRET = "dev-only-secret-do-not-use-in-production"
AUD = "hanbit-api"
ISS = "https://auth.example"


def make_token(*, expires_in: int = 300, aud: str = AUD, iss: str = ISS) -> str:
    now = int(time.time())
    payload = {
        "sub": "user-42",
        "aud": aud,
        "iss": iss,
        "iat": now,
        "exp": now + expires_in,
        "scope": "orders:read",
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


token = make_token()
print("header:", jwt.get_unverified_header(token))
print("payload:", jwt.decode(token, SECRET, algorithms=["HS256"], audience=AUD, issuer=ISS))

print("\n=== 잘못된 대상(aud) ===")
try:
    jwt.decode(make_token(aud="other-api"), SECRET, algorithms=["HS256"], audience=AUD, issuer=ISS)
except jwt.InvalidTokenError as e:
    print(type(e).__name__, e)

print("\n=== 만료된 토큰 ===")
try:
    jwt.decode(make_token(expires_in=-10), SECRET, algorithms=["HS256"], audience=AUD, issuer=ISS)
except jwt.InvalidTokenError as e:
    print(type(e).__name__, e)

print("\n=== 서명을 변조한 토큰 ===")
tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
try:
    jwt.decode(tampered, SECRET, algorithms=["HS256"], audience=AUD, issuer=ISS)
except jwt.InvalidTokenError as e:
    print(type(e).__name__, e)
