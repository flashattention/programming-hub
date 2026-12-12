"""예제 2: 로컬 HTTP 서버에 httpx.AsyncClient 로 동시 요청"""

import asyncio
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        time.sleep(0.05)  # 서버 처리 지연 흉내
        body = json.dumps({"path": self.path}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        return


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = server.server_port
threading.Thread(target=server.serve_forever, daemon=True).start()


async def main() -> None:
    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=2) as client:
        results = await asyncio.gather(
            *(client.get(f"http://127.0.0.1:{port}/orders/{i}") for i in range(5))
        )
    elapsed = time.perf_counter() - start
    print("status:", [r.status_code for r in results])
    print("bodies:", [r.json()["path"] for r in results])
    print(f"elapsed: {elapsed:.2f}s")


asyncio.run(main())
server.shutdown()
server.server_close()
