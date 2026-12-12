"""orders MCP 서버를 실제 stdio JSON-RPC 로 검사한다.

1) .mcp.json: stdio, 상대 경로, 환경 변수 확장, 비밀 값 없음
2) 서버: initialize, tools/list, tools/call
3) ORDERS_FILE 재정의가 실제 데이터에 반영되는지
"""

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

from hublab.check import fail, load_json, ok

CONFIG = "exercise/.mcp.json"
SERVER = "mcp/server.py"
PROJECT = Path("exercise")

config = load_json(CONFIG)
if not isinstance(config, dict):
    fail(".mcp.json 의 최상위는 객체여야 합니다")
servers = config.get("mcpServers")
if not isinstance(servers, dict) or "orders" not in servers:
    fail('.mcp.json 에 "orders" 서버가 없습니다')
orders = servers["orders"]
if not isinstance(orders, dict):
    fail("orders 서버 설정은 객체여야 합니다")
if orders.get("type") != "stdio":
    fail(f'orders.type 은 "stdio" 여야 합니다. 지금은 {orders.get("type")!r} 입니다')
if "url" in orders:
    fail("stdio 서버에는 url 이 필요 없습니다. 원격 서버가 아니라 로컬 프로세스입니다")
if orders.get("command") != "python3":
    fail(f'orders.command 는 "python3" 여야 합니다. 지금은 {orders.get("command")!r} 입니다')
args = orders.get("args")
if not isinstance(args, list) or SERVER not in args:
    fail(f'orders.args 에 "{SERVER}" 가 있어야 합니다. 지금은 {args!r} 입니다')
env = orders.get("env")
if not isinstance(env, dict):
    fail("orders.env 객체가 없습니다")
if env.get("ORDERS_FILE") != "${ORDERS_FILE:-data/orders.json}":
    fail("ORDERS_FILE 을 ${ORDERS_FILE:-data/orders.json} 로 두세요. 기본값과 환경 변수 확장이 함께 필요합니다")

text = Path(CONFIG).read_text(encoding="utf-8")
for marker in ("sk-live", "Bearer ", "password", "secret"):
    if marker.lower() in text.lower():
        fail(f".mcp.json 에 비밀 값으로 보이는 문자열({marker})이 있습니다. ${{VAR}} 로 바꾸세요")

server_path = PROJECT / SERVER
if not server_path.exists():
    fail(f"{server_path} 가 없습니다")
if "TODO" in server_path.read_text(encoding="utf-8"):
    fail("mcp/server.py 에 아직 TODO 가 남아 있습니다")


class Session:
    def __init__(self, env_extra: dict | None = None):
        child_env = {**os.environ, **(env_extra or {})}
        self.proc = subprocess.Popen(
            [sys.executable, SERVER],
            cwd=str(PROJECT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env=child_env,
        )
        self.queue: queue.Queue[str | None] = queue.Queue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        self.next_id = 1

    def _read(self) -> None:
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            line = line.strip()
            if line:
                self.queue.put(line)
        self.queue.put(None)

    def _send(self, message: dict) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def notify(self, method: str, params: dict | None = None) -> None:
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._send(message)

    def request(self, method: str, params: dict | None = None, timeout: float = 10.0) -> dict:
        request_id = self.next_id
        self.next_id += 1
        message = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}
        self._send(message)
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.stop()
                fail(f"{method} 응답이 {timeout}초 안에 오지 않았습니다. 서버 로그: {self.stderr_tail()}")
            try:
                raw = self.queue.get(timeout=remaining)
            except queue.Empty:
                self.stop()
                fail(f"{method} 응답이 {timeout}초 안에 오지 않았습니다. 서버 로그: {self.stderr_tail()}")
            if raw is None:
                self.stop()
                fail(f"서버가 응답 없이 종료되었습니다. stderr: {self.stderr_tail()}")
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                self.stop()
                fail(f"stdout 에 JSON 이 아닌 출력이 있습니다: {raw[:200]}. 로그는 stderr 로 보내세요")
            if data.get("id") == request_id:
                if "error" in data:
                    fail(f"{method} 가 JSON-RPC 오류를 돌려줬습니다: {data['error']}")
                return data.get("result") or {}

    def stderr_tail(self) -> str:
        if self.proc.poll() is None:
            return "(아직 실행 중)"
        assert self.proc.stderr is not None
        return self.proc.stderr.read()[-1200:]

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def start(env_extra: dict | None = None) -> tuple[Session, dict]:
    session = Session(env_extra)
    init = session.request(
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "hub-check", "version": "1"},
        },
    )
    session.notify("notifications/initialized")
    return session, init


def call(session: Session, name: str, arguments: dict) -> dict:
    return session.request("tools/call", {"name": name, "arguments": arguments})


def structured(result: dict) -> list:
    value = (result.get("structuredContent") or {}).get("result")
    if isinstance(value, list):
        return value
    for item in result.get("content") or []:
        if item.get("type") == "text":
            try:
                parsed = json.loads(item["text"])
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(parsed, list):
                return parsed
    fail(f"도구 결과에서 리스트를 찾지 못했습니다: {result}")


def payload(result: dict) -> dict:
    value = (result.get("structuredContent") or {}).get("result")
    if isinstance(value, dict):
        return value
    for item in result.get("content") or []:
        if item.get("type") == "text":
            try:
                parsed = json.loads(item["text"])
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(parsed, dict):
                return parsed
    fail(f"도구 결과에서 객체를 찾지 못했습니다: {result}")


session, init = start()
try:
    info = init.get("serverInfo") or {}
    if info.get("name") != "orders":
        fail(f"serverInfo.name 은 orders 여야 합니다. 지금은 {info.get('name')!r} 입니다")
    if info.get("version") != "0.1.0":
        fail(f"serverInfo.version 은 0.1.0 이어야 합니다. 지금은 {info.get('version')!r} 입니다")
    if not init.get("protocolVersion"):
        fail("initialize 응답에 protocolVersion 이 없습니다")

    tools_result = session.request("tools/list")
    tools = tools_result.get("tools")
    if not isinstance(tools, list):
        fail("tools/list 응답에 tools 배열이 없습니다")
    by_name = {tool.get("name"): tool for tool in tools}
    for name in ("search_orders", "get_order"):
        if name not in by_name:
            fail(f"{name} 도구가 없습니다. tools/list: {sorted(by_name)}")
        tool = by_name[name]
        if not str(tool.get("description", "")).strip():
            fail(f"{name} 도구에 description 이 없습니다")
        annotations = tool.get("annotations") or {}
        if annotations.get("readOnlyHint") is not True:
            fail(f"{name} 에 readOnlyHint=True 주석을 다세요")

    search = by_name["search_orders"].get("inputSchema") or {}
    props = search.get("properties") or {}
    if "status" not in props or props["status"].get("type") != "string":
        fail("search_orders 의 status 는 string 입력이어야 합니다")
    if "limit" not in props or props["limit"].get("type") != "integer":
        fail("search_orders 의 limit 은 integer 입력이어야 합니다")
    if "status" not in (search.get("required") or []):
        fail("search_orders 의 필수 입력에 status 가 없습니다")

    get_schema = by_name["get_order"].get("inputSchema") or {}
    if "order_id" not in (get_schema.get("properties") or {}):
        fail("get_order 에 order_id 입력이 없습니다")

    pending_one = structured(call(session, "search_orders", {"status": "pending", "limit": 1}))
    if [row.get("id") for row in pending_one] != ["A-1002"]:
        fail(f"pending limit=1 결과가 A-1002 하나여야 합니다: {pending_one}")

    pending = structured(call(session, "search_orders", {"status": "pending"}))
    if [row.get("id") for row in pending] != ["A-1002", "A-1003"]:
        fail(f"pending 기본 limit 결과가 id 오름차순 두 건이어야 합니다: {pending}")

    empty = structured(call(session, "search_orders", {"status": "refunded"}))
    if empty != []:
        fail(f"없는 상태는 빈 리스트여야 합니다: {empty}")

    one = call(session, "get_order", {"order_id": "A-1003"})
    row = payload(one)
    if row.get("total_cents") != 7800:
        fail(f"get_order('A-1003') 의 total_cents 가 7800 이어야 합니다: {one}")

    missing = call(session, "get_order", {"order_id": "A-9999"})
    if missing.get("isError") is not True:
        fail(f"없는 주문은 isError=true 여야 합니다: {missing}")
    text = " ".join(item.get("text", "") for item in missing.get("content") or [] if item.get("type") == "text")
    if "찾을 수 없" not in text:
        fail(f"없는 주문 오류 메시지에 '찾을 수 없'이 있어야 합니다: {text!r}")
finally:
    session.stop()

override = Path(".hub/mcp/one.json")
override.parent.mkdir(parents=True, exist_ok=True)
override.write_text(
    json.dumps([{"id": "Z-9001", "customer": "테스트", "status": "shipped", "total_cents": 100}], ensure_ascii=False),
    encoding="utf-8",
)
session, _ = start({"ORDERS_FILE": str(override.resolve())})
try:
    shipped = structured(call(session, "search_orders", {"status": "shipped"}))
    if [row.get("id") for row in shipped] != ["Z-9001"]:
        fail(f"ORDERS_FILE 재정의가 반영되지 않았습니다. 환경 변수를 읽는지 확인하세요: {shipped}")
finally:
    session.stop()

ok()
