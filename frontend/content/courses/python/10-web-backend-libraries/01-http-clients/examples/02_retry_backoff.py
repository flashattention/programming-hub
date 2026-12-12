"""예제 2: 일시 오류만 재시도하고 호출 횟수를 검증하기

sleep을 주입해 실제로 기다리지 않습니다. 실행 결과가 항상 같습니다.
"""

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


def request_with_retry(
    client: httpx.Client,
    url: str,
    *,
    attempts: int = 3,
    base_delay: float = 0.5,
    sleep=lambda seconds: None,
) -> httpx.Response:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = client.get(url)
        except (httpx.ConnectError, httpx.ReadTimeout) as exc:
            last_error = exc
        else:
            if response.status_code not in RETRYABLE:
                response.raise_for_status()
                return response
            last_error = httpx.HTTPStatusError(
                f"retryable status {response.status_code}",
                request=response.request,
                response=response,
            )
        if attempt < attempts - 1:
            sleep(base_delay * (2**attempt))
    assert last_error is not None
    raise last_error


def main() -> None:
    calls = {"count": 0, "delays": []}

    def flaky(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(503, json={"error": "temporary"})
        if calls["count"] == 2:
            return httpx.Response(429, headers={"Retry-After": "1"}, json={"error": "slow down"})
        return httpx.Response(200, json={"ok": True, "attempt": calls["count"]})

    transport = httpx.MockTransport(flaky)
    with httpx.Client(transport=transport, base_url="https://api.example") as client:
        response = request_with_retry(
            client,
            "/health",
            sleep=lambda seconds: calls["delays"].append(seconds),
        )
        print("최종 응답:", response.json())
        print("호출 횟수:", calls["count"])
        print("대기 시간:", calls["delays"])

    # 400은 재시도하지 않는다.
    bad_calls = {"count": 0}

    def bad_request(request: httpx.Request) -> httpx.Response:
        bad_calls["count"] += 1
        return httpx.Response(400, json={"error": "invalid"})

    with httpx.Client(transport=httpx.MockTransport(bad_request), base_url="https://api.example") as client:
        try:
            request_with_retry(client, "/health", sleep=lambda seconds: None)
        except httpx.HTTPStatusError as exc:
            print("400은 즉시 실패:", exc.response.status_code, "호출 횟수:", bad_calls["count"])


if __name__ == "__main__":
    main()
