#!/usr/bin/env bash
# 예제 1: 지금 어디에 있고, 무엇이 있는지 둘러보기
# 한빛물류 운영팀이 보내 준 inbox 폴더를 "읽기만" 합니다. 아무것도 바꾸지 않습니다.

echo "=== 1) pwd: 지금 내가 서 있는 폴더(작업 디렉터리) ==="
pwd

echo
echo "=== 2) ls: 여기에 무엇이 있나 ==="
ls

echo
echo "=== 3) ls -l inbox: 자세히 보기 (권한, 크기, 수정 시각, 이름) ==="
ls -l inbox

echo
echo "=== 4) ls -a: 점(.)으로 시작하는 숨김 파일까지 ==="
ls -a

echo
echo "=== 5) cd 로 이동하고 pwd 로 확인하기 ==="
cd inbox                 # 상대 경로: 지금 위치 기준
echo "inbox 안에서 ls:"
ls
cd contracts             # 한 단계 더 안으로
echo "contracts 안에서 ls:"
ls
cd ../..                 # .. 은 '한 단계 위'. 두 번 올라가면 처음 위치
echo "돌아온 곳의 마지막 폴더 이름: $(basename "$(pwd)")"

echo
echo "=== 6) cat: 파일 내용을 통째로 출력 ==="
cat inbox/contracts/sla.txt

echo
echo "=== 7) head / tail: 큰 파일은 앞뒤 몇 줄만 ==="
echo "--- head -n 3 (앞 3줄)"
head -n 3 inbox/orders_0412.csv
echo "--- tail -n 2 (뒤 2줄)"
tail -n 2 inbox/delivery_0412.log

echo
echo "=== 8) wc -l: 줄 수 세기 (헤더 1줄 포함) ==="
wc -l inbox/orders_0412.csv inbox/orders_0413.csv
