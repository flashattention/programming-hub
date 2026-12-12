"""정답: 주문 API를 안전하게 호출하는 클라이언트"""

from __future__ import annotations

import httpx

RETRYABLE = {429, 500, 502, 503, 504}


def fetch_with_retry(
    client: httpx.Client,
    path: str,
    *,
    attempts: int = 3,
    base_delay: float = 0.1,
    sleep=None,
) -> httpx.Response:
    if sleep is None:
        import time

        sleep = time.sleep

    last_error: httpx.HTTPStatusError | None = None
    for attempt in range(attempts):
        response = client.get(path)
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


def fetch_all_orders(client: httpx.Client, *, max_pages: int = 10) -> list[dict]:
    orders: list[dict] = []
    seen: set[str] = set()
    cursor: str | None = None
    for _ in range(max_pages):
        params: dict[str, str | int] = {"limit": 2}
        if cursor is not None:
            params["cursor"] = cursor
        response = client.get("/orders", params=params)
        response.raise_for_status()
        payload = response.json()
        for item in payload["items"]:
            if item["id"] not in seen:
                seen.add(item["id"])
                orders.append(item)
        cursor = payload.get("next_cursor")
        if cursor is None:
            return orders
    raise RuntimeError(f"페이지 상한 {max_pages}에 도달했습니다")


def summarize(orders: list[dict]) -> dict:
    by_status: dict[str, int] = {}
    for order in orders:
        by_status[order["status"]] = by_status.get(order["status"], 0) + 1
    return {
        "count": len(orders),
        "total_cents": sum(order["amount"] for order in orders),
        "by_status": by_status,
    }


if __name__ == "__main__":
    try:
        health = {"calls": 0}
        pages = {
            None: {"items": [{"id": "A", "amount": 1000, "status": "paid"}, {"id": "B", "amount": 2000, "status": "pending"}], "next_cursor": "c1"},
            "c1": {"items": [{"id": "B", "amount": 2000, "status": "pending"}, {"id": "C", "amount": 3000, "status": "paid"}], "next_cursor": "c2"},
            "c2": {"items": [{"id": "D", "amount": 4000, "status": "cancelled"}], "next_cursor": None},
        }

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/health":
                health["calls"] += 1
                if health["calls"] < 3:
                    return httpx.Response(503, json={"error": "temporary"})
                return httpx.Response(200, json={"ok": True})
            cursor = request.url.params.get("cursor")
            return httpx.Response(200, json=pages[cursor])

        delays: list[float] = []
        with httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.example") as client:
            response = fetch_with_retry(
                client, "/health", sleep=lambda seconds: delays.append(seconds)
            )
            assert response.status_code == 200, "재시도 끝에 200 응답을 받아야 합니다"
            assert health["calls"] == 3, f"503 두 번 뒤 성공이므로 호출은 3회여야 합니다: {health['calls']}"
            assert delays == [0.1, 0.2], f"백오프 대기 시간이 다릅니다: {delays}"

            orders = fetch_all_orders(client)
            assert [o["id"] for o in orders] == ["A", "B", "C", "D"], f"중복 제거·순서가 다릅니다: {orders}"

        summary = summarize(orders)
        assert summary == {
            "count": 4,
            "total_cents": 10000,
            "by_status": {"paid": 2, "pending": 1, "cancelled": 1},
        }, f"요약이 다릅니다: {summary}"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
