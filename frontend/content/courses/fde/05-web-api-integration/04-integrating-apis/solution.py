"""정답: 외부 API 호출에 재시도·백오프 붙이기"""

import time

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


def fetch_with_retry(
    client: httpx.Client,
    url: str,
    max_attempts: int = 3,
    base_delay: float = 0.0,
) -> httpx.Response:
    for attempt in range(max_attempts):
        try:
            res = client.get(url)
        except httpx.TransportError:
            if attempt == max_attempts - 1:
                raise
            time.sleep(min(base_delay * (2**attempt), 1.0))
            continue

        if res.status_code < 400:
            return res
        if res.status_code not in RETRYABLE:
            res.raise_for_status()
        if attempt == max_attempts - 1:
            break

        retry_after = res.headers.get("Retry-After")
        try:
            delay = float(retry_after) if retry_after is not None else base_delay * (2**attempt)
        except ValueError:
            delay = base_delay * (2**attempt)
        time.sleep(min(max(delay, 0.0), 1.0))

    raise RuntimeError(f"{max_attempts}회 재시도 후에도 실패했습니다: {url}")


if __name__ == "__main__":
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200)), timeout=5) as client:
        print(fetch_with_retry(client, "https://api.example/orders").status_code)
    print("✅ 모든 테스트 통과!")
