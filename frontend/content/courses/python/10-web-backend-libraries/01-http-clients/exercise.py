"""과제: 주문 API를 안전하게 호출하는 클라이언트를 완성하세요.

1) fetch_with_retry(client, path, *, attempts=3, base_delay=0.1, sleep=None)
   - GET 요청을 보냅니다.
   - 429, 500, 502, 503, 504 이면 attempts 회까지 재시도합니다.
   - 마지막 시도까지 실패하면 마지막 HTTPStatusError 를 올립니다.
   - 그 밖의 4xx 는 즉시 raise_for_status() 로 올립니다.
   - sleep 은 주입 가능하게 하고, 재시도 사이에 base_delay * 2**시도횟수 를 넘깁니다.
     (첫 재시도 전에 0.1, 두 번째 재시도 전에 0.2)

2) fetch_all_orders(client, *, max_pages=10)
   - GET /orders?limit=2 로 시작하고, 응답의 next_cursor 를 따라갑니다.
   - next_cursor 가 None 이면 멈춥니다.
   - 모든 items 를 순서대로 모으되 id 가 같은 항목은 한 번만 담습니다.
   - 페이지 수가 max_pages 를 넘으면 RuntimeError 를 올립니다.

3) summarize(orders)
   - {"count": 개수, "total_cents": amount 합, "by_status": {status: 개수}} 를 반환합니다.

실행: python exercise.py
정답: solution.py
"""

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
    # TODO: 재시도 루프를 구현하세요.
    return client.get(path)


def fetch_all_orders(client: httpx.Client, *, max_pages: int = 10) -> list[dict]:
    # TODO: 커서 페이지네이션과 id 중복 제거를 구현하세요.
    return []


def summarize(orders: list[dict]) -> dict:
    # TODO: 개수, 금액 합, 상태별 개수를 계산하세요.
    return {"count": 0, "total_cents": 0, "by_status": {}}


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
