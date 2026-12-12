#!/usr/bin/env bash
# 과제: 한빛물류 운영팀의 질문 5개에 파이프라인으로 답하기
#
# 주간 회의 전에 김지현 과장이 질문 5개를 보냈습니다. 각 답을 out/ 폴더의 파일로 저장하세요.
# 채점은 check.py 가 out/ 의 파일을 읽어서 합니다. (출력 형식을 지켜 주세요)
#
# 데이터
#   data/delivery.log   4/13 배송 로그   예) 2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부 ms=388
#   data/orders.csv     4/13~14 주문     열: order_id,order_date,customer,region,item,qty,amount,status
#   data/events.jsonl   4/14 배송 이벤트  예) {"ts": "...", "type": "DELAYED", "order_id": "HB-4002", "driver": "D11", "region": "부산", "delay_min": 45, "reason": "기상악화"}

LOG=data/delivery.log
CSV=data/orders.csv
EVENTS=data/events.jsonl
mkdir -p out

# TODO 1: 배송 로그에서 수준이 ERROR 인 줄은 모두 몇 줄인가요?
#         → out/q1.txt 에 숫자 하나만. (grep -c)
grep -c "ERROR" "$LOG" > out/q1.txt

# TODO 2: 배송 실패(status=FAILED)가 가장 많은 기사 상위 3명은 누구인가요?
#         → out/q2.txt 에 "기사 건수" 형식으로 한 줄에 한 명, 건수가 많은 순서로.  예) D01 9
#         (힌트: grep → grep -o → cut → sort → uniq -c → sort -rn → head → awk 로 칸 순서 바꾸기)
grep "status=FAILED" "$LOG" \
  | grep -o "driver=D[0-9]*" \
  | cut -d= -f2 \
  | sort | uniq -c | sort -rn \
  | head -n 3 \
  | awk '{print $2, $1}' > out/q2.txt

# TODO 3: 취소(CANCELLED)된 주문을 빼고, 지역(region)별 주문 금액(amount) 합계는 얼마인가요?
#         → out/q3.txt 에 "지역 합계" 형식으로 한 줄에 한 지역, 합계가 큰 순서로.  예) 서울 1000000
#         (힌트: awk -F, 의 조건과 배열, 헤더 줄 건너뛰기, sort -k2 -nr)
awk -F, 'NR > 1 && $8 != "CANCELLED" {total[$4] += $7} END {for (r in total) print r, total[r]}' "$CSV" \
  | sort -k2 -nr > out/q3.txt

# TODO 4: 4/14 이벤트 중 30분 이상(delay_min >= 30) 지연된 주문 번호는 무엇인가요?
#         → out/q4.txt 에 주문 번호를 한 줄에 하나씩, 오름차순으로.  예) HB-4001
#         (힌트: jq -r 'select(…) | .order_id' 와 sort)
jq -r 'select(.type == "DELAYED" and .delay_min >= 30) | .order_id' "$EVENTS" | sort > out/q4.txt

# TODO 5: 주문 CSV 를 정리한 새 파일을 만드세요.
#         - 날짜를 2026/04/13 형식에서 2026-04-13 형식으로 바꾼다
#         - 취소(CANCELLED)된 주문 줄은 뺀다
#         - 헤더 줄과 나머지 열은 그대로 둔다
#         → out/q5.csv
grep -v "CANCELLED" "$CSV" | sed 's|/|-|g' > out/q5.csv

echo "out 폴더:"
ls out
