"""예제 1: 429·5xx 를 지수 백오프와 Retry-After 로 재시도하기

- 503 → 대기 후 재시도
- 429 + Retry-After → 그 시간만큼 대기
- 400 → 재시도하지 않음
"""

import time

import httpx

attempts = 0


def handler(request: httpx.Request) -> httpx.Response:
    global attempts
    attempts += 1
    if attempts == 1:
        return httpx.Response(503, json={"error": "temporarily unavailable"})
    if attempts == 2:
        return httpx.Response(429, headers={"Retry-After": "0"}, json={"error": "rate limited"})
    return httpx.Response(200, json={"data": [{"order_id": "HB-8001"}]})


def fetch_with_retry(client: httpx.Client, url: str, max_attempts: int = 3) -> httpx.Response:
    for attempt in range(max_attempts):
        res = client.get(url)
        print(f"attempt {attempt + 1}: {res.status_code}")
        if res.status_code < 400:
            return res
        if res.status_code not in {429, 500, 502, 503, 504}:
            res.raise_for_status()
        if attempt == max_attempts - 1:
            break
        retry_after = res.headers.get("Retry-After")
        delay = float(retry_after) if retry_after else 0.05 * (2**attempt)
        time.sleep(min(delay, 1.0))
    raise RuntimeError(f"{max_attempts}회 재시도 후에도 실패했습니다")


with httpx.Client(transport=httpx.MockTransport(handler), timeout=5) as client:
    res = fetch_with_retry(client, "https://api.example/orders")
    print("result:", res.status_code, res.json())
