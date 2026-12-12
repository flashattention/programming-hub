"""예제 2: Client Credentials 흐름을 MockTransport 로 흉내 내기

1) 권한 서버에서 access_token 을 받는다.
2) 리소스 서버에 Bearer 토큰으로 호출한다.
3) 토큰이 없거나 틀리면 401 을 받는다.
"""

import httpx


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/oauth/token":
        body = request.content.decode()
        print("token request body:", body)
        return httpx.Response(
            200,
            json={
                "access_token": "at-123",
                "token_type": "Bearer",
                "expires_in": 3600,
                "scope": "orders:read",
            },
        )

    if request.url.path == "/api/orders":
        if request.headers.get("authorization") != "Bearer at-123":
            return httpx.Response(401, json={"error": "invalid_token"})
        return httpx.Response(200, json={"data": [{"order_id": "HB-8001"}]})

    return httpx.Response(404, json={"error": "not_found"})


with httpx.Client(transport=httpx.MockTransport(handler), timeout=5) as client:
    token_res = client.post(
        "https://auth.example/oauth/token",
        data={
            "grant_type": "client_credentials",
            "client_id": "fde-demo",
            "client_secret": "secret-from-vault",
            "scope": "orders:read",
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = token_res.json()["access_token"]
    print("token:", token_res.status_code, token, "expires_in:", token_res.json()["expires_in"])

    ok = client.get(
        "https://api.example/api/orders",
        headers={"Authorization": f"Bearer {token}"},
    )
    print("with token:", ok.status_code, ok.json())

    denied = client.get("https://api.example/api/orders")
    print("without token:", denied.status_code, denied.json())
