#!/usr/bin/env bash
# 예제 3: 모르는 명령을 스스로 알아내는 법 + 명령의 성공/실패 읽기

echo "=== 1) --help: 대부분의 명령이 가진 사용법 (앞 8줄만) ==="
ls --help | head -n 8

echo
echo "=== 2) 옵션 하나만 찾아보기: wc 의 -l 은 무슨 뜻? ==="
wc --help | grep -- "-l,"

echo
echo "=== 3) type: 이 이름이 무엇인지 (셸 내장인지, 프로그램 파일인지) ==="
type cd
type ls
type pwd

echo
echo "=== 4) help: cd 같은 셸 내장 명령의 도움말 (앞 4줄만) ==="
help cd | head -n 4

echo
echo "=== 5) 종료 코드 \$?: 0 이면 성공, 0 이 아니면 실패 ==="
ls inbox/orders_0412.csv
echo "→ 종료 코드: $?"

ls inbox/orders_9999.csv        # 없는 파일: 오류 메시지가 나온다
echo "→ 종료 코드: $?"

echo
echo "=== 6) 오류 메시지 읽는 법 ==="
echo "형식: <명령>: <무엇을 하다가>: <왜 실패했는지>"
cat inbox/contracts
echo "→ 종료 코드: $? (폴더는 cat 으로 읽을 수 없다)"

echo
echo "=== 7) 실패해도 스크립트는 다음 줄로 계속 간다 (기본 동작) ==="
echo "끝까지 실행되었습니다."
