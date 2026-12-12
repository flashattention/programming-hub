#!/usr/bin/env bash
# 예제 3: sed(바꾸기) · awk(칸 단위 계산) · jq(JSON)
# data/orders.csv: 4/13~4/14 주문 32건,  data/events.jsonl: 4/14 배송 이벤트(한 줄에 JSON 하나)

CSV=data/orders.csv
EVENTS=data/events.jsonl

echo "=== sed 1) s/찾을것/바꿀것/ : 날짜 형식 2026/04/13 → 2026-04-13 (앞 3줄) ==="
sed 's|/|-|g' "$CSV" | head -n 3

echo
echo "=== sed 2) -n 'Np' : N번째 줄만 / 'M,Np' : 범위 ==="
sed -n '2,3p' "$CSV"

echo
echo "=== sed 3) '/패턴/d' : 패턴이 있는 줄 지우기 (CANCELLED 제외 후 남은 줄 수) ==="
sed '/CANCELLED/d' "$CSV" | wc -l

echo
echo "=== awk 1) -F, 로 쉼표 구분. \$1, \$7 은 첫째·일곱째 칸 ==="
awk -F, 'NR <= 4 {print $1, $7}' "$CSV"

echo
echo "=== awk 2) 조건 { 동작 } : 금액이 50만 원 이상인 주문 ==="
awk -F, 'NR > 1 && $7 >= 500000 {print $1, $3, $7}' "$CSV"

echo
echo "=== awk 3) 합계: 변수에 더해 가다가 END 에서 출력 ==="
awk -F, 'NR > 1 {sum += $7} END {print "총 주문 금액:", sum, "/ 건수:", NR - 1}' "$CSV"

echo
echo "=== awk 4) 그룹별 합계: 배열[키] += 값 (지역별 주문 금액) ==="
awk -F, 'NR > 1 {total[$4] += $7} END {for (r in total) print r, total[r]}' "$CSV" | sort -k2 -nr

echo
echo "=== jq 1) . : 보기 좋게 펼치기 (첫 이벤트만) ==="
head -n 1 "$EVENTS" | jq .

echo
echo "=== jq 2) .필드 로 값 꺼내기, -r 은 따옴표 없는 원문 ==="
head -n 3 "$EVENTS" | jq -r '.order_id'

echo
echo "=== jq 3) select(조건): 조건에 맞는 것만 통과 ==="
jq -c 'select(.type == "FAILED")' "$EVENTS"

echo
echo "=== jq 4) 여러 필드를 탭으로 묶어 표처럼 (@tsv) ==="
jq -r 'select(.type == "DELAYED") | [.order_id, .driver, .delay_min, .reason] | @tsv' "$EVENTS"

echo
echo "=== jq 5) 중첩 필드: .proof.signed_by (없으면 null) ==="
jq -r 'select(.type == "DELIVERED") | .proof.signed_by' "$EVENTS" | sort | uniq -c | sort -rn

echo
echo "=== jq 6) jq 로 뽑고 셸 도구로 세기: 이벤트 종류별 건수 ==="
jq -r '.type' "$EVENTS" | sort | uniq -c | sort -rn

echo
echo "=== jq 7) -s 로 전체를 배열 하나로 읽어 집계: 평균 지연 시간(분) ==="
jq -s '[.[] | select(.type == "DELAYED") | .delay_min] | add / length' "$EVENTS"
