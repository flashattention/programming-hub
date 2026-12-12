#!/usr/bin/env bash
# 예제 2: 만들고(mkdir), 복사하고(cp), 옮기고(mv), 지우기(rm)
# 원본 inbox 는 그대로 두고, sandbox 라는 연습 폴더 안에서만 작업합니다.

echo "=== 1) mkdir -p: 중간 폴더까지 한 번에 만들기 ==="
mkdir -p sandbox/raw sandbox/logs
ls sandbox

echo
echo "=== 2) cp: 복사 (원본은 남는다) ==="
cp inbox/orders_0412.csv sandbox/raw/
cp inbox/orders_0412.csv sandbox/raw/orders_backup.csv   # 복사하면서 이름 바꾸기
ls sandbox/raw

echo
echo "=== 3) 와일드카드 *: 패턴에 맞는 파일을 한꺼번에 ==="
echo "셸이 실제로 펼친 결과:" inbox/orders_*.csv
cp inbox/orders_*.csv sandbox/raw/
ls sandbox/raw

echo
echo "=== 4) cp -r: 폴더를 통째로 복사 ==="
cp -r inbox/contracts sandbox/contracts
ls sandbox/contracts

echo
echo "=== 5) mv: 옮기기 = 이름 바꾸기 ==="
cp inbox/delivery_0412.log sandbox/           # 연습용 사본
mv sandbox/delivery_0412.log sandbox/logs/2026-04-12.log
ls sandbox/logs

echo
echo "=== 6) 공백이 든 이름은 따옴표로 감싼다 ==="
echo "임시 보고서" > "sandbox/old report.txt"   # > 는 출력을 파일에 저장
ls sandbox
mv "sandbox/old report.txt" sandbox/old_report.txt
echo "이름 변경 후:"
ls sandbox

echo
echo "=== 7) rm: 삭제 (휴지통이 없다!) ==="
rm sandbox/raw/orders_backup.csv
rm -r sandbox/contracts                        # 폴더는 -r
ls sandbox sandbox/raw

echo
echo "=== 8) 원본은 그대로인지 확인 ==="
ls inbox
