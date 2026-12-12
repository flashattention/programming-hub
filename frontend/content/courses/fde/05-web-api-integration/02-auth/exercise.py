"""과제: JWT access token 검증 함수를 완성하세요.

검증 조건
- 알고리즘은 HS256 만 허용
- 서명 검증
- exp, iat 클레임 필수
- audience 는 "hanbit-api"
- issuer 는 "https://auth.example"

실행: python exercise.py
정답: solution.py
"""

import time

import jwt

SECRET = "dev-only-secret-do-not-use-in-production"
AUD = "hanbit-api"
ISS = "https://auth.example"


def make_token(**overrides) -> str:
    now = int(time.time())
    payload = {"sub": "user-42", "aud": AUD, "iss": ISS, "iat": now, "exp": now + 300}
    payload.update(overrides)
    return jwt.encode(payload, SECRET, algorithm="HS256")


def verify_access_token(token: str) -> dict:
    # TODO: jwt.decode 에 algorithms, audience, issuer, require 옵션을 넘기세요.
    return {}


if __name__ == "__main__":
    try:
        good = make_token()
        payload = verify_access_token(good)
        assert payload["sub"] == "user-42", "sub 클레임이 다릅니다"
        assert payload["aud"] == AUD and payload["iss"] == ISS

        wrong_aud = make_token(aud="other-api")
        try:
            verify_access_token(wrong_aud)
        except jwt.InvalidTokenError:
            pass
        else:
            raise AssertionError("audience 가 다른 토큰을 거부해야 합니다")

        expired = make_token(exp=int(time.time()) - 10)
        try:
            verify_access_token(expired)
        except jwt.InvalidTokenError:
            pass
        else:
            raise AssertionError("만료된 토큰을 거부해야 합니다")

        tampered = good[:-1] + ("A" if good[-1] != "A" else "B")
        try:
            verify_access_token(tampered)
        except jwt.InvalidTokenError:
            pass
        else:
            raise AssertionError("서명이 변조된 토큰을 거부해야 합니다")

        no_exp = jwt.encode({"sub": "user-42", "aud": AUD, "iss": ISS, "iat": int(time.time())}, SECRET, algorithm="HS256")
        try:
            verify_access_token(no_exp)
        except jwt.InvalidTokenError:
            pass
        else:
            raise AssertionError("exp 가 없는 토큰을 거부해야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
