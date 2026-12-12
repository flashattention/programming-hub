# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    HUB_RUST_JOBS=2 \
    RUSTUP_HOME=/root/.rustup \
    CARGO_HOME=/root/.cargo \
    PATH="/app/.venv/bin:/root/.cargo/bin:$PATH"

# 실행 샌드박스에 필요한 OS 도구와 빌드 도구
RUN apt-get update && apt-get install -y --no-install-recommends \
      bash build-essential ca-certificates curl git jq pkg-config procps \
      libssl-dev libsqlite3-dev sqlite3 util-linux \
    && rm -rf /var/lib/apt/lists/*

# Node 22 샌드박스
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

# Rust 샌드박스 (rustc + cargo)
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
      | sh -s -- -y --profile minimal --default-toolchain stable

WORKDIR /app

# 의존성 레이어를 먼저 만든다
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev && uv cache clean
RUN uv python install 3.14t

COPY . .

# Node 샌드박스 패키지
RUN cd sandbox/node && npm ci && npm cache clean --force

# Rust 크레이트 rlib 과 임베딩 모델·tiktoken 캐시를 이미지에 포함한다
RUN uv run python scripts/setup_rust.py \
    && rm -rf data/rust/target /root/.cargo/registry /root/.cargo/git
RUN uv run python scripts/fetch_models.py

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
