#!/usr/bin/env bash
# 예제 1: 권한 읽기와 바꾸기 (ls -l, stat, chmod)
# 한빛물류 일일 리포트 스크립트와 DB 접속 정보 파일을 만들어 놓고 권한을 다뤄 봅니다.

mkdir -p perm_demo && cd perm_demo
echo 'echo "[리포트] 오늘 배송 완료 5건, 실패 1건"' > daily_report.sh
echo 'DB_PASSWORD=hanbit-wms-1234' > db.env

echo "=== 1) 나는 누구인가 ==="
echo "사용자: $(whoami)   (id: $(id -u), 그룹: $(id -gn))"

echo
echo "=== 2) ls -l: 맨 앞 10글자가 종류와 권한 ==="
ls -l

echo
echo "=== 3) stat: 같은 권한을 숫자(8진수)와 글자로 나란히 ==="
stat -c '%a  %A  %n' daily_report.sh db.env

echo
echo "=== 4) 비밀 파일은 소유자만 읽고 쓰게: chmod 600 ==="
chmod 600 db.env
stat -c '%a  %A  %n' db.env

echo
echo "=== 5) 실행 권한이 없는 스크립트를 ./ 로 실행하면? ==="
./daily_report.sh
echo "→ 종료 코드: $?  (126 = 찾았지만 실행할 수 없음)"

echo
echo "=== 6) bash 에게 '읽어서 실행해 줘'라고 하면 x 권한 없이도 된다 ==="
bash daily_report.sh

echo
echo "=== 7) chmod u+x: 소유자(u)에게 실행(x) 권한 더하기(+) ==="
chmod u+x daily_report.sh
stat -c '%a  %A  %n' daily_report.sh
./daily_report.sh

echo
echo "=== 8) 기호 방식 연습: 누구(u/g/o/a) 연산(+/-/=) 무엇(r/w/x) ==="
chmod go-r daily_report.sh;  stat -c '%a  %A  ← go-r  (그룹·기타의 읽기 제거)' daily_report.sh
chmod a+r  daily_report.sh;  stat -c '%a  %A  ← a+r   (모두에게 읽기 추가)' daily_report.sh
chmod g=rx,o= daily_report.sh; stat -c '%a  %A  ← g=rx,o= (그룹은 정확히 r-x, 기타는 없음)' daily_report.sh

echo
echo "=== 9) 숫자 방식 연습: r=4, w=2, x=1 을 더한다 ==="
for mode in 644 600 755 750 700; do
  chmod "$mode" daily_report.sh
  stat -c '%a  %A' daily_report.sh
done

echo
echo "=== 10) 디렉터리의 권한: x 는 '안으로 들어갈 수 있음' ==="
mkdir -p reports
stat -c '%a  %A  %n' reports
echo "새 파일·폴더의 기본 권한을 정하는 umask: $(umask)"
