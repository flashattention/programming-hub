"""예제 2: httpx.MockTransport 로 커서 페이지네이션을 따라가기

실제 네트워크 없이 서버 응답을 흉내 내어, 다음 페이지 종료 조건과
요청 파라미터가 어떻게 바뀌는지 확인한다.
"""

import httpx

calls = []


def handler(request: httpx.Request) -> httpx.Response:
    calls.append(str(request.url))
    if request.url.path != "/api/orders":
        return httpx.Response(404, json={"error": {"code": "NOT_FOUND"}})

    cursor = request.url.params.get("cursor")
    if cursor is None:
        return httpx.Response(
            200,
            json={
                "data": [{"order_id": "HB-8001"}, {"order_id": "HB-8002"}],
                "meta": {"next_cursor": "abc"},
            },
        )
    return httpx.Response(
        200,
        json={"data": [{"order_id": "HB-8003"}], "meta": {"next_cursor": None}},
    )


with httpx.Client(
    transport=httpx.MockTransport(handler),
    base_url="https://api.example",
    timeout=5,
) as client:
    cursor = None
    ids = []
    for page in range(1, 4):
        params = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        res = client.get("/api/orders", params=params)
        print(f"page {page}: {res.status_code} {res.url}")
        body = res.json()
        ids.extend(row["order_id"] for row in body["data"])
        cursor = body["meta"]["next_cursor"]
        if not cursor:
            break

print("ids:", ids)
print("requests:", calls)
