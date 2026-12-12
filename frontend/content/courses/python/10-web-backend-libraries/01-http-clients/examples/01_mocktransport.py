"""예제 1: MockTransport로 요청과 응답 계약 확인하기

외부 네트워크 없이 GET, 쿼리 파라미터, 상태 코드 분기를 연습합니다.
"""

import httpx


def handler(request: httpx.Request) -> httpx.Response:
    # 클라이언트가 실제로 보낸 경로와 쿼리를 검증한다.
    assert request.url.path == "/orders"
    assert request.url.params["status"] == "paid"
    assert request.headers["X-Client"] == "hub-demo"

    if request.url.params.get("cursor") == "page-2":
        return httpx.Response(
            200,
            json={"items": [{"id": "ORD-3", "amount": 12000}], "next_cursor": None},
        )
    return httpx.Response(
        200,
        json={
            "items": [
                {"id": "ORD-1", "amount": 30000},
                {"id": "ORD-2", "amount": 8500},
            ],
            "next_cursor": "page-2",
        },
    )


def main() -> None:
    transport = httpx.MockTransport(handler)
    with httpx.Client(
        transport=transport,
        base_url="https://shop.example",
        headers={"X-Client": "hub-demo"},
        timeout=5.0,
    ) as client:
        first = client.get("/orders", params={"status": "paid"})
        first.raise_for_status()
        payload = first.json()
        print("1페이지:", payload["items"], "다음:", payload["next_cursor"])

        second = client.get(
            "/orders",
            params={"status": "paid", "cursor": payload["next_cursor"]},
        )
        second.raise_for_status()
        print("2페이지:", second.json()["items"])

        print("상태 코드:", first.status_code, "Content-Type:", first.headers["content-type"])


if __name__ == "__main__":
    main()
