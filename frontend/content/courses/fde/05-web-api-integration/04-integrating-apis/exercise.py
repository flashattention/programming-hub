"""과제: 외부 API 호출에 재시도·백오프를 붙이세요.

`fetch_with_retry(client, url, max_attempts, base_delay)`
- 2xx/3xx 면 응답을 반환
- 429·500·502·503·504 는 재시도
- 429 에 Retry-After 가 있으면 그 초만큼 대기
- 그 밖의 4xx 는 raise_for_status() 로 즉시 예외
- 네트워크 오류(httpx.TransportError)는 재시도
- max_attempts 를 넘으면 RuntimeError

실행: python exercise.py
정답: solution.py
"""

import time

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


def fetch_with_retry(
    client: httpx.Client,
    url: str,
    max_attempts: int = 3,
    base_delay: float = 0.0,
) -> httpx.Response:
    # TODO: 재시도 루프를 구현하세요.
    return client.get(url)


def make_client(steps):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        step = steps[min(len(calls) - 1, len(steps) - 1)]
        if isinstance(step, Exception):
            raise step
        status, headers = step
        return httpx.Response(status, headers=headers)

    return httpx.Client(transport=httpx.MockTransport(handler), timeout=5), calls


if __name__ == "__main__":
    try:
        client, calls = make_client([(503, {}), (200, {})])
        res = fetch_with_retry(client, "https://api.example/orders", base_delay=0)
        assert res.status_code == 200 and len(calls) == 2, "503 후 재시도해 200 을 받아야 합니다"

        client, calls = make_client([(429, {"Retry-After": "0"}), (200, {})])
        res = fetch_with_retry(client, "https://api.example/orders", base_delay=0)
        assert res.status_code == 200 and len(calls) == 2, "429 후 Retry-After 만큼 기다렸다가 재시도해야 합니다"

        client, calls = make_client([(400, {})])
        try:
            fetch_with_retry(client, "https://api.example/orders", base_delay=0)
        except httpx.HTTPStatusError:
            pass
        else:
            raise AssertionError("400 은 재시도하지 말고 즉시 HTTPStatusError 를 내야 합니다")

        client, calls = make_client([(500, {})])
        try:
            fetch_with_retry(client, "https://api.example/orders", max_attempts=2, base_delay=0)
        except RuntimeError:
            pass
        else:
            raise AssertionError("재시도 횟수를 넘으면 RuntimeError 를 내야 합니다")

        client, calls = make_client([httpx.ConnectError("boom"), (200, {})])
        res = fetch_with_retry(client, "https://api.example/orders", base_delay=0)
        assert res.status_code == 200 and len(calls) == 2, "네트워크 오류도 재시도해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
