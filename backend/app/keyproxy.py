"""API 키 주입 프록시.

사용자가 브라우저에서 보낸 LLM API 키를 사용자 코드(샌드박스)에 직접 넘기지 않는다.
샌드박스에는 가짜 키와 로컬 프록시 주소만 주고, 실행별 토큰을 받은 이 프록시가 진짜 키를 붙여
허용된 추론 엔드포인트로만 전달한다. 프록시는 유닉스 소켓에서 듣고, 샌드박스 안의 포워더
(sandbox/launch.py)가 127.0.0.1 → 유닉스 소켓으로 이어 준다. 그래서 샌드박스의 네트워크를
완전히 끊어도 LLM 호출은 가능하다. (AgentLab keyproxy 의 다중 제공자·유닉스 소켓 버전)
"""

from __future__ import annotations

import asyncio
import os
import secrets
import tempfile
from contextlib import asynccontextmanager

import httpx
import uvicorn
from starlette.applications import Starlette
from starlette.background import BackgroundTask
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

PROVIDERS = {
    "anthropic": {
        "upstream": "https://api.anthropic.com",
        "allow": ("v1/messages", "v1/messages/count_tokens", "v1/messages/batches", "v1/models"),
        "auth": lambda key: {"x-api-key": key},
    },
    "openai": {
        "upstream": "https://api.openai.com",
        "allow": ("v1/chat/completions", "v1/responses", "v1/embeddings", "v1/models"),
        "auth": lambda key: {"authorization": f"Bearer {key}"},
    },
}
DROP_REQ = {"host", "authorization", "x-api-key", "content-length", "accept-encoding", "connection"}
DROP_RESP = {"content-length", "content-encoding", "transfer-encoding", "connection"}

_keys: dict[str, dict[str, str]] = {}
_uds: str | None = None
_client: httpx.AsyncClient | None = None
_loop: asyncio.AbstractEventLoop | None = None
_lock: asyncio.Lock | None = None
_tasks: set[asyncio.Task] = set()


def _err(message: str, status: int) -> JSONResponse:
    return JSONResponse({"type": "error", "error": {"type": "invalid_request_error", "message": f"Programming Hub: {message}"}}, status)


async def _forward(request: Request):
    token, provider, path = request.path_params["token"], request.path_params["provider"], request.path_params["path"]
    keys = _keys.get(token)
    spec = PROVIDERS.get(provider)
    if not keys or not spec or provider not in keys:
        return _err("만료되었거나 잘못된 실행 토큰입니다.", 401)
    if not any(path == a or path.startswith(a + "/") for a in spec["allow"]):
        return _err(f"샌드박스에서 허용하지 않는 엔드포인트입니다 (/{path}).", 403)
    headers = {k: v for k, v in request.headers.items() if k.lower() not in DROP_REQ}
    headers.update(spec["auth"](keys[provider]))
    assert _client is not None
    upstream = _client.build_request(request.method, f"{spec['upstream']}/{path}", params=request.query_params, headers=headers, content=await request.body())
    try:
        resp = await _client.send(upstream, stream=True)
    except httpx.HTTPError as e:
        return _err(f"LLM API 연결 실패 ({e.__class__.__name__})", 502)
    out = {k: v for k, v in resp.headers.items() if k.lower() not in DROP_RESP}
    return StreamingResponse(resp.aiter_raw(), status_code=resp.status_code, headers=out, background=BackgroundTask(resp.aclose))


_app = Starlette(routes=[Route("/{token}/{provider}/{path:path}", _forward, methods=["GET", "POST", "DELETE"])])


async def _ensure_started() -> str:
    global _uds, _client, _loop, _lock
    loop = asyncio.get_running_loop()
    if _loop is not loop:
        _loop, _lock, _uds, _client = loop, asyncio.Lock(), None, None
    assert _lock is not None
    async with _lock:
        if _uds is not None:
            return _uds
        _client = httpx.AsyncClient(timeout=httpx.Timeout(180, connect=10))
        path = os.path.join(tempfile.mkdtemp(prefix="hub-proxy-"), "proxy.sock")
        server = uvicorn.Server(uvicorn.Config(_app, uds=path, log_level="warning", access_log=False, lifespan="off"))
        server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
        _tasks.add(loop.create_task(server.serve()))
        for _ in range(300):
            if server.started:
                break
            await asyncio.sleep(0.01)
        else:
            raise RuntimeError("키 프록시를 시작하지 못했습니다.")
        os.chmod(path, 0o666)  # 사용자 네임스페이스 안(매핑된 uid)에서도 연결할 수 있게
        _uds = path
        return path


@asynccontextmanager
async def proxied_keys(keys: dict[str, str]):
    """실행 하나 동안 쓸 샌드박스 환경변수를 돌려준다. 블록을 벗어나면 토큰은 바로 무효가 된다."""
    keys = {p: k for p, k in keys.items() if p in PROVIDERS and k}
    if not keys:
        yield {}
        return
    uds = await _ensure_started()
    token = secrets.token_urlsafe(24)
    _keys[token] = keys
    try:
        yield {"HUB_PROXY_UDS": uds, "HUB_PROXY_TOKEN": token, "HUB_PROXY_PROVIDERS": ",".join(keys)}
    finally:
        _keys.pop(token, None)
