#!/usr/bin/env bash
# 예제 3: 안전한 스크립트 — set -euo pipefail, 인자, 함수, 조건, 반복
# 작은 스크립트 파일을 만들어 실행해 보며 안전 옵션이 있을 때와 없을 때를 비교합니다.

run() {   # run 파일: 스크립트를 실행하고 종료 코드를 보여 준다
  bash "$1" 2>&1 | sed 's/^/    /'
  echo "    → 종료 코드: ${PIPESTATUS[0]}"
}

echo "=== 1) 옵션 없이: 중간에 실패해도 끝까지 간다 ==="
cat > unsafe.sh <<'SH'
cp data/없는파일.log backup.log
echo "백업 완료! (사실은 실패했는데 완료라고 출력)"
SH
run unsafe.sh

echo
echo "=== 2) set -e: 명령이 실패하면 그 자리에서 멈춘다 ==="
cat > safe_e.sh <<'SH'
set -e
cp data/없는파일.log backup.log
echo "백업 완료!"
SH
run safe_e.sh

echo
echo "=== 3) set -u: 정의하지 않은 변수를 쓰면 멈춘다 (오타 방지) ==="
cat > unsafe_u.sh <<'SH'
REPORT_DIR=out
echo "삭제 대상: $REPORT_DRI/tmp  ← 오타 때문에 '/tmp' 가 되어 버렸다"
SH
run unsafe_u.sh
cat > safe_u.sh <<'SH'
set -u
REPORT_DIR=out
echo "삭제 대상: $REPORT_DRI/tmp"
SH
run safe_u.sh

echo
echo "=== 4) set -o pipefail: 파이프 중간의 실패도 실패로 본다 ==="
cat > unsafe_pipe.sh <<'SH'
set -e
grep "FAILED" data/없는파일.log | wc -l
echo "집계 완료 (0건이라고 믿게 된다)"
SH
run unsafe_pipe.sh
cat > safe_pipe.sh <<'SH'
set -euo pipefail
grep "FAILED" data/없는파일.log | wc -l
echo "집계 완료"
SH
run safe_pipe.sh

echo
echo "=== 5) 제대로 쓴 스크립트: 인자, 함수, if, for, trap ==="
cat > count_failed.sh <<'SH'
#!/usr/bin/env bash
# 사용법: count_failed.sh 날짜 [날짜 …]
set -euo pipefail

if [[ $# -eq 0 ]]; then                      # $# : 인자의 개수
  echo "사용법: $0 날짜 [날짜 …]" >&2         # 안내와 오류는 표준 오류로
  exit 64
fi

TMP=$(mktemp)                                # 임시 파일
trap 'rm -f "$TMP"' EXIT                     # 어떻게 끝나든 임시 파일 정리

count_failed() {                             # 함수: 로그 파일 하나의 실패 건수
  local file="$1"                            # local: 함수 안에서만 쓰는 변수
  grep -c "status=FAILED" "$file" || true    # 0건이면 grep 이 1 을 반환 → set -e 에 걸리지 않게
}

for day in "$@"; do                          # "$@" : 모든 인자
  log="data/delivery_${day}.log"
  if [[ ! -f "$log" ]]; then                 # -f : 파일이 있는가
    echo "로그가 없습니다: $log" >&2
    exit 2
  fi
  n=$(count_failed "$log")                   # $( ) : 명령의 출력을 값으로
  echo "$day 실패 ${n}건" | tee -a "$TMP"
done
echo "점검한 날짜 수: $(wc -l < "$TMP")"
SH
echo "--- 인자 없이"
run count_failed.sh
echo "--- 날짜 두 개"
bash count_failed.sh 2026-04-13 2026-04-14 | sed 's/^/    /'
echo "--- 없는 날짜가 섞이면 그 자리에서 멈춘다"
bash count_failed.sh 2026-04-13 2026-04-15 2026-04-14 2>&1 | sed 's/^/    /'
echo "    → 종료 코드: ${PIPESTATUS[0]}"
