"""예제 1: 로컬 HTTP 서버로 요청·응답 메시지를 직접 관찰하기

- GET 성공, GET 404, POST 201, 같은 Idempotency-Key 재시도
- 외부 네트워크 없이 127.0.0.1 에서만 동작한다.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ORDERS = {"HB-8001": {"order_id": "HB-8001", "status": "PAID", "total_cents": 42000}}
IDEMPOTENCY = {}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict, headers: dict | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/orders/HB-8001":
            self._send(200, ORDERS["HB-8001"], {"X-Request-Id": "req-1"})
        else:
            self._send(404, {"error": {"code": "NOT_FOUND", "message": "주문이 없습니다"}})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        key = self.headers.get("Idempotency-Key")
        if key and key in IDEMPOTENCY:
            self._send(200, IDEMPOTENCY[key], {"Idempotent-Replayed": "true"})
            return
        result = {
            "order_id": "HB-9002",
            "status": "PAID",
            "product_id": payload.get("product_id"),
            "qty": payload.get("qty"),
        }
        if key:
            IDEMPOTENCY[key] = result
        self._send(201, result, {"Location": "/orders/HB-9002"})

    def log_message(self, *args) -> None:  # 서버 로그를 조용히
        return


server = HTTPServer(("127.0.0.1", 0), Handler)
port = server.server_port
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"


def call(method: str, path: str, body: dict | None = None, headers: dict | None = None) -> None:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = Request(
        base + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    try:
        with urlopen(req, timeout=5) as res:
            print(f"\n{method} {path} -> {res.status}")
            print("content-type:", res.headers.get("Content-Type"))
            print("x-request-id:", res.headers.get("X-Request-Id"))
            print("location:", res.headers.get("Location"))
            print("idempotent-replayed:", res.headers.get("Idempotent-Replayed"))
            print("body:", res.read().decode("utf-8"))
    except HTTPError as e:
        print(f"\n{method} {path} -> {e.code}")
        print("body:", e.read().decode("utf-8"))


call("GET", "/orders/HB-8001")
call("GET", "/orders/HB-9999")
call("POST", "/orders", {"product_id": "P-200", "qty": 2}, {"Idempotency-Key": "pay-HB-9002"})
call("POST", "/orders", {"product_id": "P-200", "qty": 2}, {"Idempotency-Key": "pay-HB-9002"})

server.shutdown()
server.server_close()
