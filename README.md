# Programming Hub

읽고, 바로 실행하고, 채점받으며 배우는 한국어 프로그래밍 학습 플랫폼입니다. 각 강의 옆에 Monaco 기반 IDE가 붙어 있고, 예제 실행과 과제 채점을 브라우저에서 바로 할 수 있습니다.

## 라이브

- 사이트: https://programming-hub-mauve.vercel.app
- 실행 API: https://flashattention-programming-hub-api.fly.dev
- API 상태: https://flashattention-programming-hub-api.fly.dev/api/health

## 구성

```
frontend/  Next.js 16 App Router · React 19 · Tailwind CSS 4
           content/courses/<course>/<module>/<lesson>/ 에 강의·퀴즈·예제·과제가 있습니다.
backend/   FastAPI 실행 서버 · Python 3.14
           Python · TypeScript/JavaScript · Rust · bash · SQL 코드를 격리된 프로세스에서 실행합니다.
docs/      docs/AUTHORING.md(집필 규칙), docs/curriculum/*.md(코스 설계)
```

- 강의는 파일 시스템에서 읽으며 데이터베이스를 사용하지 않습니다.
- 학습 진도·퀴즈 답안·API 키는 브라우저에만 저장됩니다.
- LLM이 필요한 실습은 `backend/sandbox/python/hublab`을 사용합니다. API 키가 없으면 결정적 Mock으로 동작합니다.

## 실행

### 1. 백엔드

```bash
cd backend
uv run python scripts/fetch_models.py   # 임베딩 모델·tiktoken 캐시 (최초 1회)
uv run uvicorn app.main:app --reload --port 8000
```

Rust 강의까지 실행하려면 Rust 툴체인을 설치한 뒤 다음을 한 번 실행합니다.

```bash
cd backend
uv run python scripts/setup_rust.py
```

TypeScript/JavaScript 샌드박스 패키지는 다음으로 설치합니다.

```bash
cd backend/sandbox/node
npm install
```

### 2. 프런트엔드

```bash
cd frontend
npm install
cp .env.example .env.local   # 필요하면 NEXT_PUBLIC_API_URL 수정
npm run dev
```

기본 API 주소는 `http://localhost:8000`입니다.

## 배포

- 프런트엔드는 Vercel에 배포할 수 있습니다. Vercel 프로젝트의 **Root Directory를 `frontend`로 지정**하고 `NEXT_PUBLIC_API_URL`에 백엔드 주소를 넣습니다.
- 백엔드는 Vercel Functions에서 실행할 수 없습니다. `backend/Dockerfile`과 `backend/fly.toml`로 Fly.io에 배포하는 구성을 제공합니다.

자세한 절차와 보안 주의사항은 [docs/DEPLOY.md](docs/DEPLOY.md)를 참고하십시오.

## 강의 검증

```bash
cd backend
uv run python scripts/check_content.py <course>/<module> -v
```

Mermaid 도표 문법은 다음으로 검사합니다.

```bash
cd frontend
node scripts/check-mermaid.mjs <course>/<module>
```

## 저장소에 포함하지 않는 것

`.venv`, `node_modules`, `.next`, `backend/data`(ONNX 모델·tiktoken 캐시·Rust 크레이트 빌드), `__pycache__` 등 의존성과 생성물은 `.gitignore`로 제외합니다. 모델과 Rust 의존성은 위의 스크립트로 재생성합니다.

## 현재 콘텐츠 상태

- 13개 코스, 147개 강의가 작성되어 있습니다.
- `cs-network`는 18/18강으로 완성되어 있습니다.
- `cs-db`는 아직 본문이 없고, 여러 코스가 모듈 단위로 집필 중입니다.
- 전체 계획과 집필 규칙은 `docs/curriculum/`와 `docs/AUTHORING.md`를 참고하십시오.
