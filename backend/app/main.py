"""Programming Hub 실행 서버."""

from __future__ import annotations

import json
import logging
import os
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .runner import RunError, stream_run, toolchains

app = FastAPI(title="Programming Hub API", version="1.0.0")
log = logging.getLogger("hub")

origins = [o.strip() for o in os.getenv("HUB_CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
MAX_BODY = int(float(os.getenv("HUB_MAX_BODY_MB", 4)) * 1024 * 1024)
MAX_KEY_LEN = 500


@app.middleware("http")
async def limit_body(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/run":
        # 브라우저·정상 클라이언트는 항상 Content-Length 를 보낸다. 청크 전송으로
        # 본문 크기 제한을 우회하지 못하게 /api/run 은 길이를 요구한다.
        if request.headers.get("transfer-encoding"):
            return JSONResponse({"detail": "청크 전송은 지원하지 않습니다."}, status_code=411)
        length = request.headers.get("content-length")
        if not length or not length.isdigit():
            return JSONResponse({"detail": "Content-Length 가 필요합니다."}, status_code=411)
        if int(length) > MAX_BODY:
            return JSONResponse({"detail": f"요청이 너무 큽니다 (최대 {MAX_BODY // 1024 // 1024}MB)."}, status_code=413)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=os.getenv("HUB_CORS_ORIGIN_REGEX") or None,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["content-type", "x-anthropic-key", "x-openai-key"],
    max_age=600,
)

RATE_RUN = int(os.getenv("HUB_RATE_RUN", 40))  # IP 당 분당 실행 수
TRUSTED_HOPS = int(os.getenv("HUB_TRUSTED_PROXY_HOPS", 1))
_hits: dict[str, deque] = defaultdict(deque)


def _client_ip(req: Request) -> str:
    """X-Forwarded-For 의 왼쪽 값은 위조할 수 있으므로 신뢰하는 프록시가 덧붙인 오른쪽 값만 쓴다."""
    direct = req.client.host if req.client else "?"
    fwd = [p.strip() for p in (req.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
    if TRUSTED_HOPS <= 0 or not fwd:
        return direct
    return fwd[-TRUSTED_HOPS] if len(fwd) >= TRUSTED_HOPS else fwd[0]


def _cleanup_hits(now: float) -> None:
    """IP 사전이 무한히 커지지 않게 오래된 버킷을 제거한다."""
    for ip, bucket in list(_hits.items()):
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if not bucket:
            _hits.pop(ip, None)


def rate_limit(req: Request) -> None:
    now = time.time()
    if len(_hits) > 5000:
        _cleanup_hits(now)
    q = _hits[_client_ip(req)]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_RUN:
        raise HTTPException(429, f"요청이 너무 많습니다. 1분에 {RATE_RUN}회까지 실행할 수 있습니다.")
    q.append(now)


class RunRequest(BaseModel):
    files: dict[str, str] = Field(..., description="경로 → 소스코드")
    entry: str = Field(..., min_length=1, max_length=300)
    check: str | None = Field(None, max_length=300, description="엔트리 실행 뒤에 돌릴 채점 스크립트 경로 (예: check.py)")
    timeout: int = Field(30, ge=1, le=120)
    stdin: str | None = Field(None, max_length=100_000)
    model: str | None = Field(None, max_length=100)


@app.get("/api/health")
async def health():
    return {"ok": True, "toolchains": toolchains()}


@app.post("/api/run")
async def run(req: Request, body: RunRequest):
    """NDJSON 스트리밍으로 실행 이벤트를 전달한다."""
    rate_limit(req)
    keys = {
        "anthropic": (req.headers.get("x-anthropic-key") or "").strip(),
        "openai": (req.headers.get("x-openai-key") or "").strip(),
    }
    if any(len(v) > MAX_KEY_LEN for v in keys.values()):
        raise HTTPException(400, "API 키 헤더가 너무 깁니다.")

    async def gen():
        try:
            async for ev in stream_run(body.files, body.entry, check=body.check, api_keys=keys, model=body.model, timeout=body.timeout, stdin=body.stdin):
                yield json.dumps(ev, ensure_ascii=False) + "\n"
        except RunError as e:
            yield json.dumps({"type": "error", "message": str(e)}, ensure_ascii=False) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"})
