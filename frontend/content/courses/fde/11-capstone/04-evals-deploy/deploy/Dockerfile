# 한빛물류 문의 에이전트 — 예시 배포 이미지
# Docker 가 있는 환경에서 빌드하는 템플릿입니다. 이 샌드박스에서는 빌드하지 않습니다.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# root 가 아닌 전용 사용자로 실행합니다.
RUN groupadd --system app && useradd --system --gid app --create-home app

WORKDIR /app

# 의존성은 이미지 빌드 시 고정 버전으로 설치합니다.
COPY deploy/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY data/policies/ ./data/policies/

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
