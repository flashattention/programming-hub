#!/usr/bin/env bash
# 예제 2: grep · cut · sort · uniq 로 로그에 질문하기
# "어제 배송은 어땠나요?"를 숫자로 답해 봅니다.

LOG=data/delivery.log

echo "=== Q1) 로그 수준별 줄 수는? (셋째 칸만 뽑아 → 정렬 → 같은 것끼리 세기) ==="
# 로그 한 줄: 날짜 시각 수준 구분 order=… driver=… region=… status=…
# 수준 뒤 공백 개수가 들쭉날쭉하므로(INFO␣␣, ERROR␣) 공백을 나누는 데 강한 awk 로 셋째 칸을 뽑는다
awk '{print $3}' "$LOG" | sort | uniq -c

echo
echo "=== Q2) 배송 실패는 몇 건? (grep -c: 일치한 줄 수) ==="
grep -c "status=FAILED" "$LOG"

echo
echo "=== Q3) ERROR 인데 배송 실패가 아닌 줄은? (grep 을 이어 붙이면 AND, -v 는 '아닌 것') ==="
grep "ERROR" "$LOG" | grep -v "status=FAILED"

echo
echo "=== Q4) 실패한 주문의 기사만 뽑으면? (grep -o: 일치한 부분만) ==="
grep "status=FAILED" "$LOG" | grep -o "driver=D[0-9]*" | head -n 5

echo
echo "=== Q5) 기사별 실패 건수 순위 (이 강의의 핵심 관용구) ==="
grep "status=FAILED" "$LOG" \
  | grep -o "driver=D[0-9]*" \
  | cut -d= -f2 \
  | sort \
  | uniq -c \
  | sort -rn

echo
echo "=== Q6) 실패 사유별 건수 ==="
grep "status=FAILED" "$LOG" | grep -o "reason=[^ ]*" | cut -d= -f2 | sort | uniq -c | sort -rn

echo
echo "=== Q7) 오전(08~11시)에 지연된 건은? (-E: 확장 정규식, ^ 는 줄의 시작) ==="
grep -E "^2026-04-13 (08|09|10|11):" "$LOG" | grep "status=DELAYED"

echo
echo "=== Q8) 처리 시간(ms)이 가장 길었던 3건 (-t 구분자, -k 몇째 칸, -n 숫자로, -r 거꾸로) ==="
grep -o "order=[^ ]*.*ms=[0-9]*" "$LOG" | sed 's/ driver.* ms=/ /' | sort -t' ' -k2 -nr | head -n 3

echo
echo "=== Q9) CSV 에서 칸 고르기: cut -d, -f (주문번호와 상태만, 앞 4줄) ==="
cut -d, -f1,8 data/orders.csv | head -n 4

echo
echo "=== Q10) 주문 상태별 건수 (tail -n +2: 둘째 줄부터 = 헤더 건너뛰기) ==="
tail -n +2 data/orders.csv | cut -d, -f8 | sort | uniq -c | sort -rn

echo
echo "=== 주의) uniq 는 '붙어 있는' 중복만 합친다 — sort 를 빼먹으면? ==="
echo "sort 없이: $(grep -o "driver=D[0-9]*" "$LOG" | uniq | wc -l)종류  /  sort 후: $(grep -o "driver=D[0-9]*" "$LOG" | sort | uniq | wc -l)종류"
