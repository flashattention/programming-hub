"""정답: JWT access token 검증 함수"""

import time

import jwt

SECRET = "dev-only-secret-do-not-use-in-production"
AUD = "hanbit-api"
ISS = "https://auth.example"


def verify_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET,
        algorithms=["HS256"],
        audience=AUD,
        issuer=ISS,
        options={"require": ["exp", "iat"]},
    )


if __name__ == "__main__":
    now = int(time.time())
    token = jwt.encode(
        {"sub": "user-42", "aud": AUD, "iss": ISS, "iat": now, "exp": now + 300},
        SECRET,
        algorithm="HS256",
    )
    print(verify_access_token(token))
    print("✅ 모든 테스트 통과!")
