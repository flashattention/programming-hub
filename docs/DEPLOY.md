# 배포 가이드

프런트엔드는 Vercel, 백엔드(FastAPI 실행 서버)는 Fly.io에 배포하는 구성을 기준으로 합니다. 백엔드는 사용자 코드를 서브프로세스로 실행하고 Rust·Node 툴체인과 ONNX 모델을 사용하므로 Vercel Functions 로는 실행할 수 없습니다.

```
사용자 ──> Vercel (Next.js, frontend/)
                │  NEXT_PUBLIC_API_URL
                ▼
           Fly.io (FastAPI, backend/)
                ├─ Python 3.14 샌드박스
                ├─ Node 22 샌드박스
                ├─ Rust 2024 샌드박스
                └─ hublab (Mock LLM + ONNX 임베딩)
```

## 1. 백엔드: Fly.io

### 사전 준비

- Fly.io 계정과 결제 수단. 이 구성은 `shared-cpu-2x`·4GB 메모리 Machine을 사용하며, 기본값은 유휴 시 정지하는 scale-to-zero입니다. 사용량이 많으면 무료 범위를 넘을 수 있습니다.
- `flyctl` 설치 및 로그인

```bash
fly auth login
```

### 앱 생성과 배포

`backend/fly.toml`의 `app` 이름이 이미 사용 중이면 다른 이름으로 바꿉니다. 이름을 바꾸면 아래 URL도 함께 바뀝니다.

```bash
cd backend
fly apps create flashattention-programming-hub-api
fly deploy
```

첫 배포는 Python 의존성(torch CPU 포함), Node 샌드박스, Rust 크레이트 29개, 임베딩 모델을 이미지에 넣기 때문에 **10~30분 정도** 걸릴 수 있습니다. 이미지 크기도 수 GB입니다.

배포 후 상태를 확인합니다.

```bash
curl -s https://flashattention-programming-hub-api.fly.dev/api/health
```

응답의 `toolchains`에서 `python`, `node`, `rust`, `netns` 값을 확인합니다.

```json
{"ok":true,"toolchains":{"python":"3.14.x","python_free_threaded":true,"node":true,"rust":true,"netns":true}}
```

`netns`가 `false`이면 사용자 코드에 대한 네트워크 네임스페이스 격리가 동작하지 않는 것입니다. 이 상태로 공개 인터넷에 노출하면 사용자 코드가 외부 네트워크에 접근할 수 있으므로, 공개 배포를 중단하거나 별도 격리 계층을 추가해야 합니다. Fly Machine 자체는 Firecracker VM으로 격리되지만, 한 Machine 안에서 여러 실행이 공유된다는 점을 기억해야 합니다.

### 환경 변수

`backend/fly.toml`의 `[env]`에 기본값이 들어 있습니다.

| 변수 | 기본값 | 의미 |
|---|---|---|
| `HUB_CORS_ORIGINS` | `http://localhost:3000` | 허용할 Origin 목록(쉼표 구분) |
| `HUB_CORS_ORIGIN_REGEX` | `https://[a-z0-9-]+\.vercel\.app` | Vercel 도메인 패턴 |
| `HUB_TRUSTED_PROXY_HOPS` | `1` | Fly 프록시가 붙인 `X-Forwarded-For`만 신뢰 |
| `HUB_RATE_RUN` | `20` | IP당 분당 실행 수 |
| `HUB_MAX_CONCURRENCY` | `2` | 동시 실행 수 (4GB 메모리 기준) |
| `HUB_MEM_LIMIT_MB` | `1536` | Python 실행 1건의 주소 공간 상한 |
| `HUB_NPROC_LIMIT` | `512` | 프로세스 수 상한 |
| `HUB_NETNS` | `auto` | `unshare -rn` 가능 여부 자동 감지 |

커스텀 도메인을 Vercel에 연결했다면 `HUB_CORS_ORIGINS`에 그 도메인을 추가하고 다시 배포합니다.

```bash
# 예: fly.toml 을 고친 뒤
fly deploy
```

### 비용·리소스 조정

`fly.toml`의 `[[vm]]`에서 메모리와 CPU를 조정할 수 있습니다.

```toml
[[vm]]
  memory = "4gb"
  cpu_kind = "shared"
  cpus = 2
```

메모리를 줄이면 torch·ONNX 모델 로딩이나 Rust 컴파일이 실패할 수 있습니다. 기본값은 `min_machines_running = 0`(scale-to-zero)이라 유휴 시 Machine이 정지하고, 첫 요청에서 10~30초 정도 깨어나는 지연이 있습니다. 항상 켜 두려면 값을 `1`로 올리되 비용이 크게 늘어납니다.

## 2. 프런트엔드: Vercel

1. [vercel.com/new](https://vercel.com/new)에서 `flashattention/programming-hub`를 Import합니다.
2. **Root Directory를 `frontend`로 설정합니다.** 저장소 루트에는 `package.json`이 없습니다.
3. Framework Preset은 Next.js를 그대로 사용합니다.
4. Environment Variable을 추가합니다.
   - `NEXT_PUBLIC_API_URL` = `https://flashattention-programming-hub-api.fly.dev`
5. Deploy합니다.

`NEXT_PUBLIC_API_URL`은 빌드 시점에 번들에 들어가므로, 값을 바꾸면 Vercel에서 **Redeploy** 해야 합니다.

배포 후 Vercel 도메인이 `https://programming-hub-xxxx.vercel.app` 형태로 나옵니다. 이 도메인은 `HUB_CORS_ORIGIN_REGEX` 패턴에 포함되므로 별도 설정 없이 CORS가 통과합니다. 커스텀 도메인을 연결하면 `HUB_CORS_ORIGINS`에 추가해야 합니다.

## 3. 배포 후 확인

```bash
# 백엔드 헬스 체크
curl -s https://flashattention-programming-hub-api.fly.dev/api/health

# 프런트엔드 페이지
curl -sI https://<vercel-도메인> | head
```

브라우저에서 강의를 열고 예제를 실행해 봅니다. IDE 콘솔에 “실행 서버(...)에 연결할 수 없습니다”가 나오면 `NEXT_PUBLIC_API_URL` 값과 백엔드 상태를 확인합니다.

## 4. 보안 주의사항

이 백엔드는 **사용자가 입력한 코드를 실행하는 서비스**입니다. 공개 인터넷에 그대로 노출하기 전에 다음을 확인하십시오.

- `netns`가 `true`인지 확인합니다. `false`이면 외부 네트워크 접근이 가능합니다.
- `HUB_RATE_RUN`, `HUB_MAX_CONCURRENCY`, `HUB_MEM_LIMIT_MB`, `HUB_NPROC_LIMIT`로 자원 사용을 제한합니다.
- Fly Machine은 Firecracker VM으로 격리되지만, 한 Machine 안의 동시 실행은 같은 파일 시스템·프로세스 공간을 공유합니다.
- 공개 서비스로 운영하려면 실행 전용 Worker(별도 VM/컨테이너, egress 차단, gVisor 등)로 분리하는 것을 권장합니다.
- API 키를 받는 기능을 공개한다면 HTTPS, 키 마스킹, 로그 미기록 정책을 함께 검토합니다.
