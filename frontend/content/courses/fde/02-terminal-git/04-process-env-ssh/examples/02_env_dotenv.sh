#!/usr/bin/env bash
# 예제 2: 환경 변수, .env 파일, 그리고 SSH 키
# 설정과 비밀 값을 코드 밖에 두는 방법을 연습합니다.

echo "=== 1) 이미 있는 환경 변수들 ==="
echo "HOME=$(basename "$HOME")  (홈 디렉터리의 마지막 이름만 표시)"
echo "LANG=$LANG"
echo "PATH 에 등록된 폴더 수: $(echo "$PATH" | tr ':' '\n' | wc -l)  (명령을 찾아보는 폴더 목록, 앞에서부터 찾는다)"

echo
echo "=== 2) 셸 변수 vs 환경 변수: export 해야 자식 프로세스가 본다 ==="
REGION="부산"                      # 셸 변수: 이 셸 안에서만 보인다
echo "내 셸에서:   REGION=$REGION"
bash -c 'echo "자식 bash 에서: REGION=${REGION:-(없음)}"'
export REGION                      # 환경 변수로 승격
bash -c 'echo "export 후 자식: REGION=${REGION:-(없음)}"'

echo
echo "=== 3) 명령 한 번에만 적용: 변수=값 명령 ==="
LOG_LEVEL=debug bash -c 'echo "이 명령 안에서: LOG_LEVEL=$LOG_LEVEL"'
echo "명령이 끝난 뒤:  LOG_LEVEL=${LOG_LEVEL:-(없음)}"

echo
echo "=== 4) .env 파일: 환경별 설정과 비밀 값을 모아 둔다 ==="
cat > .env <<'ENV'
# 한빛물류 리포트 작업 설정 (스테이징)
HANBIT_ENV=staging
WMS_HOST=wms-stg.hanbit.internal
WMS_API_TOKEN=hb-stg-7f3a91c2
ENV
chmod 600 .env                     # 비밀이 들어 있으므로 소유자만
stat -c '%a %n' .env
echo "(내용을 화면에 그대로 찍지 않는다. 이름만 확인)"
grep -v '^#' .env | cut -d= -f1

echo
echo "=== 5) .env 불러오기: set -a 로 '지금부터 정의하는 변수는 자동 export' ==="
set -a
source .env
set +a
echo "HANBIT_ENV=$HANBIT_ENV"
bash -c 'echo "자식 프로세스도 본다: WMS_HOST=$WMS_HOST"'

echo
echo "=== 6) 비밀 값은 가려서 출력한다 ==="
echo "WMS_API_TOKEN=${WMS_API_TOKEN:0:6}…(총 ${#WMS_API_TOKEN}자)"

echo
echo "=== 7) 기본값과 필수 검사 ==="
echo "REPORT_DIR=${REPORT_DIR:-out/reports}   ← 없으면 기본값 사용 (\${변수:-기본값})"
( : "${SLACK_WEBHOOK:?SLACK_WEBHOOK 이 설정되지 않았습니다}" ) 2>&1 | sed 's/^.*: SLACK/SLACK/'
echo "↑ \${변수:?메시지}: 없으면 메시지를 내고 즉시 멈춘다 (괄호 안의 하위 셸만 멈췄다)"

echo
echo "=== 8) .env 는 Git 에 올리지 않는다: 값이 빠진 견본만 공유 ==="
sed 's/=.*/=/' .env > .env.example
cat .env.example

echo
echo "=== 9) SSH 키 쌍 만들기 (접속은 하지 않고 파일만 만든다) ==="
if command -v ssh-keygen > /dev/null; then
  mkdir -p demo_ssh && chmod 700 demo_ssh
  ssh-keygen -t ed25519 -N "" -C "fde@hanbit-project" -f demo_ssh/id_ed25519 -q
  stat -c '%a %n' demo_ssh demo_ssh/id_ed25519 demo_ssh/id_ed25519.pub
  echo "공개 키(서버에 등록하는 쪽)의 형식: $(cut -d' ' -f1 demo_ssh/id_ed25519.pub) AAAA…생략… $(cut -d' ' -f3 demo_ssh/id_ed25519.pub)"
  echo "개인 키(절대 공유하지 않는 쪽)의 첫 줄: $(head -n 1 demo_ssh/id_ed25519)"
else
  echo "(이 환경에는 ssh-keygen 이 없어 건너뜁니다)"
fi
