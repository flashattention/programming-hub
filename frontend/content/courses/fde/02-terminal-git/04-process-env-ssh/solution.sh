#!/usr/bin/env bash
# 과제: 한빛물류 일일 배송 점검 스크립트 완성하기
#
# 매일 아침 cron 으로 돌릴 점검 스크립트의 뼈대입니다. TODO 5개를 채워 완성하세요.
#   1) 안전 옵션 켜기
#   2) .env 에서 설정 불러오기 (권한도 바로잡기)
#   3) count_status 함수: 로그 파일에서 특정 배송 상태의 건수 세기
#   4) write_report 함수: 하루치 요약 리포트 파일 쓰기
#   5) stop_worker 함수: 백그라운드 작업을 PID 파일로 찾아 멈추기
#
# 데이터: data/delivery_2026-04-13.log, data/delivery_2026-04-14.log
#   예) 2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부 ms=388

# TODO 1: 안전 옵션 세 가지(-e, -u, -o pipefail)를 켜세요.
set -euo pipefail

# ---- 준비: 고객이 전달한 설정 파일 (수정하지 마세요) ----
cat > .env <<'ENV'
# 한빛물류 리포트 작업 설정
HANBIT_ENV=staging
REPORT_DIR=out/reports
WMS_API_TOKEN=hb-test-token-0413
ENV
chmod 644 .env      # 전달받은 상태: 누구나 읽을 수 있다

# TODO 2: (a) .env 를 소유자만 읽고 쓸 수 있게 바꾸고
#         (b) .env 의 변수들을 "자식 프로세스에서도 보이도록" 불러오세요. (set -a / source / set +a)
chmod 600 .env
set -a
source .env
set +a

# TODO 3: count_status 파일 상태
#   - 파일이 없으면: 표준 오류(>&2)에 "파일이 없습니다: <파일 경로>" 를 출력하고 return 2
#   - 있으면: "status=<상태>" 가 들어 있는 줄 수를 출력한다
#   - 0건이어도 0 을 출력하고 성공(종료 코드 0)해야 한다
#   예) count_status data/delivery_2026-04-13.log FAILED   →  10
count_status() {
  local file="$1" status="$2"
  if [[ ! -f "$file" ]]; then
    echo "파일이 없습니다: $file" >&2
    return 2
  fi
  grep -c "status=$status" "$file" || true
}

# TODO 4: write_report 날짜
#   - 로그 파일은 data/delivery_<날짜>.log
#   - $REPORT_DIR 폴더가 없으면 만든다 (.env 에서 불러온 값을 쓴다. 경로를 직접 적지 않는다)
#   - $REPORT_DIR/<날짜>.txt 에 아래 다섯 줄을 쓴다 (count_status 를 불러서 숫자를 구한다)
#       env=<HANBIT_ENV 값>
#       date=<날짜>
#       delivered=<DELIVERED 건수>
#       failed=<FAILED 건수>
#       delayed=<DELAYED 건수>
write_report() {
  local day="$1"
  local log="data/delivery_${day}.log"
  mkdir -p "$REPORT_DIR"
  {
    echo "env=$HANBIT_ENV"
    echo "date=$day"
    echo "delivered=$(count_status "$log" DELIVERED)"
    echo "failed=$(count_status "$log" FAILED)"
    echo "delayed=$(count_status "$log" DELAYED)"
  } > "$REPORT_DIR/$day.txt"
}

# ---- 준비: 백그라운드 작업 시작 함수 (수정하지 마세요) ----
start_worker() {
  sleep 300 > /dev/null 2>&1 &      # 오래 걸리는 동기화 작업을 흉내 낸다
  echo $! > worker.pid              # PID 를 파일에 적어 둔다
}

# TODO 5: stop_worker
#   - worker.pid 에 적힌 PID 의 프로세스에 종료 요청(SIGTERM)을 보내고
#   - 끝날 때까지 기다린 뒤 (wait … 2>/dev/null || true)
#   - worker.pid 파일을 지운다
stop_worker() {
  local pid
  pid=$(cat worker.pid)
  kill "$pid"
  wait "$pid" 2>/dev/null || true
  rm -f worker.pid
}

# ---- 실행 (채점과 무관, 눈으로 보기 위한 출력) ----
echo "환경: ${HANBIT_ENV:-(불러오지 못함)}"
write_report 2026-04-13 || true
cat "${REPORT_DIR:-out/reports}/2026-04-13.txt" 2>/dev/null || echo "(리포트가 아직 없습니다)"

# ---- 자가 채점 (아래는 수정하지 마세요) ----
fail=0
check() {   # check "설명" 검사명령...  → 검사명령이 성공(종료 코드 0)하면 통과
  local msg="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "  ✅ $msg"; else echo "  ❌ $msg"; fail=1; fi
}
has_safe_opts() { [[ $- == *e* && $- == *u* ]] && shopt -qo pipefail; }
child_env() { bash -c "echo \${$1:-}"; }                 # 자식 프로세스에서 보이는 환경 변수 값
out_of() { "$@" 2>/dev/null || true; }                   # 명령의 표준 출력만 (실패해도 계속)
report_is() {                                            # report_is 날짜 delivered failed delayed
  local f="${REPORT_DIR:-}/$1.txt"
  [[ -f "$f" ]] && [[ "$(cat "$f")" == "$(printf 'env=staging\ndate=%s\ndelivered=%s\nfailed=%s\ndelayed=%s' "$1" "$2" "$3" "$4")" ]]
}

echo
echo "채점 결과"
check "TODO 1: set -euo pipefail 로 안전 옵션 세 가지를 모두 켜야 합니다" has_safe_opts

check "TODO 2: .env 의 권한은 600 이어야 합니다 (지금: $(stat -c '%a' .env))" test "$(stat -c '%a' .env)" = 600
check "TODO 2: .env 를 불러와 HANBIT_ENV 가 staging 이어야 합니다" test "${HANBIT_ENV:-}" = staging
check "TODO 2: 자식 프로세스에서도 REPORT_DIR 이 보여야 합니다 (set -a 또는 export)" test "$(child_env REPORT_DIR)" = out/reports
check "TODO 2: 자식 프로세스에서도 WMS_API_TOKEN 이 보여야 합니다" test "$(child_env WMS_API_TOKEN)" = hb-test-token-0413

check "TODO 3: count_status data/delivery_2026-04-13.log FAILED → 10 (지금: $(out_of count_status data/delivery_2026-04-13.log FAILED))" \
  test "$(out_of count_status data/delivery_2026-04-13.log FAILED)" = 10
check "TODO 3: count_status data/delivery_2026-04-13.log DELIVERED → 24" \
  test "$(out_of count_status data/delivery_2026-04-13.log DELIVERED)" = 24
check "TODO 3: count_status data/delivery_2026-04-14.log DELAYED → 5" \
  test "$(out_of count_status data/delivery_2026-04-14.log DELAYED)" = 5
check "TODO 3: 0건인 상태(RETURNED)는 0 을 출력해야 합니다 (지금: '$(out_of count_status data/delivery_2026-04-14.log RETURNED)')" \
  test "$(out_of count_status data/delivery_2026-04-14.log RETURNED)" = 0
check "TODO 3: 0건이어도 종료 코드는 0(성공)이어야 합니다 (grep -c 는 0건일 때 1 을 반환합니다 → || true)" \
  count_status data/delivery_2026-04-14.log RETURNED
rc=0; err=$(count_status data/없는파일.log FAILED 2>&1 >/dev/null) || rc=$?
check "TODO 3: 없는 파일이면 종료 코드 2 를 반환해야 합니다 (지금: $rc)" test "$rc" -eq 2
check "TODO 3: 없는 파일이면 표준 오류에 '파일이 없습니다: 경로' 를 출력해야 합니다 (>&2)" \
  test "$err" = "파일이 없습니다: data/없는파일.log"

rm -rf "${REPORT_DIR:-out/reports}"
write_report 2026-04-13 >/dev/null 2>&1 || true
write_report 2026-04-14 >/dev/null 2>&1 || true
check "TODO 4: write_report 2026-04-13 → \$REPORT_DIR/2026-04-13.txt (delivered=24, failed=10, delayed=2)" report_is 2026-04-13 24 10 2
check "TODO 4: write_report 2026-04-14 → \$REPORT_DIR/2026-04-14.txt (delivered=14, failed=6, delayed=5)" report_is 2026-04-14 14 6 5

rm -f worker.pid
start_worker
pid=$(cat worker.pid)
stop_worker >/dev/null 2>&1 || true
sleep 0.3
check "TODO 5: stop_worker 를 부르면 작업 프로세스(PID $pid)가 종료되어야 합니다" bash -c "! kill -0 $pid"
check "TODO 5: stop_worker 는 worker.pid 파일을 지워야 합니다" test ! -e worker.pid
kill "$pid" 2>/dev/null || true      # 채점 뒤 정리: 남아 있는 작업 종료

if [[ $fail -ne 0 ]]; then
  echo
  echo "아직 통과하지 못한 항목이 있습니다. ❌ 표시된 설명을 보고 해당 TODO 를 고쳐 보세요."
  exit 1
fi
echo
echo "✅ 모든 테스트 통과!"
