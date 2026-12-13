# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    HUB_RUST_JOBS=2 \
    RUSTUP_HOME=/opt/rustup \
    CARGO_HOME=/opt/cargo \
    UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_PYTHON=/usr/local/bin/python3.14 \
    PATH="/app/.venv/bin:/opt/cargo/bin:$PATH"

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
      | sh -s -- -y --profile minimal --default-toolchain stable \
    && chmod -R a+rX /opt/rustup /opt/cargo

WORKDIR /app

# 의존성 레이어를 먼저 만든다
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --python /usr/local/bin/python3.14 && uv cache clean
RUN uv python install 3.14t && chmod -R a+rX /opt/uv-python

COPY . .

# Node 샌드박스 패키지
RUN cd sandbox/node && npm ci && npm cache clean --force

# Rust 크레이트 rlib 과 임베딩 모델·tiktoken 캐시를 이미지에 포함한다
RUN /app/.venv/bin/python scripts/setup_rust.py \
    && rm -rf data/rust/target /root/.cargo/registry /root/.cargo/git
RUN /app/.venv/bin/python scripts/fetch_models.py

# 사용자 코드가 서버 프로세스와 같은 root 로 실행되지 않도록 비root 사용자로 내린다.
# 실행 작업 디렉터리는 /tmp(HUB_WORK_ROOT)에 만들고, 앱 트리는 읽기 전용으로 만든다.
RUN useradd --create-home --uid 10001 runner \
    && mkdir -p /tmp/hub-runs \
    && chown runner:runner /tmp/hub-runs
USER runner
ENV HOME=/home/runner

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
