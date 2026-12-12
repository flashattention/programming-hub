"""예제 2: 커서 페이지네이션을 끝까지 순회하기"""

import httpx

pages = {
    None: {"data": [{"order_id": "HB-8001"}, {"order_id": "HB-8002"}], "meta": {"next_cursor": "abc"}},
    "abc": {"data": [{"order_id": "HB-8003"}], "meta": {"next_cursor": None}},
}
calls = []


def handler(request: httpx.Request) -> httpx.Response:
    calls.append(str(request.url))
    cursor = request.url.params.get("cursor")
    return httpx.Response(200, json=pages[cursor])


def collect(client: httpx.Client, url: str) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    cursor = None

    for _ in range(100):
        params = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        res = client.get(url, params=params)
        res.raise_for_status()
        body = res.json()
        for row in body["data"]:
            if row["order_id"] not in seen:
                seen.add(row["order_id"])
                ids.append(row["order_id"])
        cursor = body.get("meta", {}).get("next_cursor")
        if not cursor:
            return ids

    raise RuntimeError("페이지가 100개를 넘었습니다")


with httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.example", timeout=5) as client:
    ids = collect(client, "/orders")
    print("ids:", ids)
    print("requests:", calls)
