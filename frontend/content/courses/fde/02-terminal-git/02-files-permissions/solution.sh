#!/usr/bin/env bash
# 과제: 한빛물류 리포트 서버의 deploy 폴더 점검하기
#
# 전임자가 급하게 만든 배포 폴더를 넘겨받았습니다. 점검해 보니 문제가 여럿입니다.
#   - DB 비밀번호 파일을 누구나 읽을 수 있다
#   - 리포트 스크립트에 실행 권한이 없다
#   - 공유 폴더에 아무나 쓸 수 있다
#   - current 링크가 예전 릴리스를 가리킨다
#   - 로그와 임시 파일이 쌓여 있는데 무엇이 크고 오래됐는지 모른다
#
# 아래 "준비" 구역이 문제 상태의 deploy/ 폴더를 만듭니다(수정하지 마세요).
# 그 아래 TODO 7개를 채우세요. 사용할 명령: chmod, ln, find, 그리고 > (출력을 파일로 저장)

# ---- 준비: 점검 대상 폴더 만들기 (수정하지 마세요) ----
rm -rf deploy big_logs.txt old_logs.txt
mkdir -p deploy/bin deploy/config deploy/shared deploy/cache
mkdir -p deploy/releases/2026-04-12 deploy/releases/2026-04-13 deploy/logs/archive
echo 'echo "report ok"' > deploy/bin/run_report.sh
echo 'DB_PASSWORD=hanbit-wms-1234' > deploy/config/db_password.txt
echo 'REGION=KR' > deploy/config/app.conf
echo '2026-04-12' > deploy/releases/2026-04-12/VERSION
echo '2026-04-13' > deploy/releases/2026-04-13/VERSION
ln -s releases/2026-04-12 deploy/current
seq 1 9000 > deploy/logs/wms-sync.log                    # 큰 로그, 최근
seq 1 8000 > deploy/logs/app-2026-03-01.log              # 큰 로그, 오래됨
seq 1 7000 > deploy/logs/archive/app-2026-02-01.log      # 큰 로그, 오래됨
echo 'small' > deploy/logs/app-2026-04-12.log            # 작은 로그, 최근
echo 'small' > deploy/logs/archive/cron-2026-02-15.log   # 작은 로그, 오래됨
seq 1 9000 > deploy/logs/dump.csv                        # 크지만 로그가 아님
echo 'x' > deploy/cache/a.tmp
echo 'x' > deploy/logs/b.tmp
echo 'x' > deploy/releases/2026-04-12/c.tmp
touch -d "40 days ago" deploy/logs/app-2026-03-01.log
touch -d "70 days ago" deploy/logs/archive/app-2026-02-01.log
touch -d "55 days ago" deploy/logs/archive/cron-2026-02-15.log
chmod 644 deploy/bin/run_report.sh deploy/config/db_password.txt deploy/config/app.conf
chmod 777 deploy/shared

# TODO 1: deploy/config/db_password.txt 를 소유자만 읽고 쓸 수 있게 바꾸세요. (그룹·기타는 권한 없음)
chmod 600 deploy/config/db_password.txt

# TODO 2: deploy/bin/run_report.sh 를 소유자는 읽기·쓰기·실행, 그룹은 읽기·실행, 기타는 권한 없음으로 바꾸세요.
chmod 750 deploy/bin/run_report.sh

# TODO 3: deploy/shared 폴더에서 "기타 사용자의 쓰기 권한만" 제거하세요. (나머지 권한은 그대로: 777 → 775)
chmod o-w deploy/shared

# TODO 4: deploy/current 링크가 releases/2026-04-13 을 가리키도록 바꾸세요.
#         링크에는 상대 경로 releases/2026-04-13 이 적혀야 합니다. (힌트: ln -sfn 대상 링크이름)
ln -sfn releases/2026-04-13 deploy/current

# TODO 5: deploy 아래에서 크기가 10KiB 보다 큰 .log 파일을 찾아 경로를 big_logs.txt 에 저장하세요.
find deploy -type f -name '*.log' -size +10k > big_logs.txt

# TODO 6: deploy 아래에서 마지막 수정이 30일보다 오래된 .log 파일을 찾아 경로를 old_logs.txt 에 저장하세요.
find deploy -type f -name '*.log' -mtime +30 > old_logs.txt

# TODO 7: deploy 아래의 모든 .tmp 파일을 삭제하세요. (서로 다른 폴더에 3개가 흩어져 있습니다. 다른 파일은 지우면 안 됩니다)
find deploy -type f -name '*.tmp' -delete

# 점검 결과 확인 (채점과 무관, 눈으로 보기 위한 출력)
echo "권한 상태:"
stat -c '  %a  %A  %n' deploy/config/db_password.txt deploy/bin/run_report.sh deploy/shared
echo "current → $(readlink deploy/current)"

# ---- 자가 채점 (아래는 수정하지 마세요) ----
fail=0
check() {   # check "설명" 검사명령...  → 검사명령이 성공(종료 코드 0)하면 통과
  local msg="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "  ✅ $msg"; else echo "  ❌ $msg"; fail=1; fi
}
mode() { stat -c '%a' "$1" 2>/dev/null; }                        # 권한을 숫자로
names() { sed 's|.*/||' "$1" 2>/dev/null | sort | tr '\n' ' '; }   # 파일에 적힌 경로들의 이름만, 정렬해서 한 줄로

echo
echo "채점 결과"
check "TODO 1: config/db_password.txt 의 권한은 600 이어야 합니다 (지금: $(mode deploy/config/db_password.txt))" \
  test "$(mode deploy/config/db_password.txt)" = 600
check "TODO 1: config/app.conf 의 권한은 그대로 644 여야 합니다 (비밀 파일만 바꾸세요)" \
  test "$(mode deploy/config/app.conf)" = 644
check "TODO 2: bin/run_report.sh 의 권한은 750 이어야 합니다 (지금: $(mode deploy/bin/run_report.sh))" \
  test "$(mode deploy/bin/run_report.sh)" = 750
check "TODO 2: ./deploy/bin/run_report.sh 로 직접 실행할 수 있어야 합니다" \
  test "$(./deploy/bin/run_report.sh 2>/dev/null)" = "report ok"
check "TODO 3: shared 폴더의 권한은 775 여야 합니다 (지금: $(mode deploy/shared))" \
  test "$(mode deploy/shared)" = 775
check "TODO 4: deploy/current 는 심볼릭 링크여야 합니다" test -L deploy/current
check "TODO 4: 링크에는 상대 경로 releases/2026-04-13 이 적혀 있어야 합니다 (지금: $(readlink deploy/current 2>/dev/null))" \
  test "$(readlink deploy/current 2>/dev/null)" = "releases/2026-04-13"
check "TODO 4: deploy/current/VERSION 을 읽으면 2026-04-13 이 나와야 합니다" \
  test "$(cat deploy/current/VERSION 2>/dev/null)" = "2026-04-13"
check "TODO 5: big_logs.txt 에는 10KiB 보다 큰 .log 파일 3개가 있어야 합니다 (지금: $(names big_logs.txt))" \
  test "$(names big_logs.txt)" = "app-2026-02-01.log app-2026-03-01.log wms-sync.log "
check "TODO 6: old_logs.txt 에는 30일 넘게 수정되지 않은 .log 파일 3개가 있어야 합니다 (지금: $(names old_logs.txt))" \
  test "$(names old_logs.txt)" = "app-2026-02-01.log app-2026-03-01.log cron-2026-02-15.log "
check "TODO 7: deploy 아래에 .tmp 파일이 남아 있으면 안 됩니다 (남은 개수: $(find deploy -name '*.tmp' 2>/dev/null | wc -l))" \
  test "$(find deploy -name '*.tmp' 2>/dev/null | wc -l)" -eq 0
check "TODO 7: .tmp 가 아닌 파일 11개는 그대로 있어야 합니다 (지금: $(find deploy -type f 2>/dev/null | wc -l)개)" \
  test "$(find deploy -type f ! -name '*.tmp' 2>/dev/null | wc -l)" -eq 11

if [[ $fail -ne 0 ]]; then
  echo
  echo "아직 통과하지 못한 항목이 있습니다. ❌ 표시된 설명을 보고 해당 TODO 를 고쳐 보세요."
  exit 1
fi
echo
echo "✅ 모든 테스트 통과!"
