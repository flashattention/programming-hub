"""채점: out/ 폴더의 답안 파일을 데이터에서 직접 계산한 정답과 비교한다."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from hublab.check import fail, ok, read


def answer(path: str, todo: str) -> list[str]:
    """답안 파일을 읽어 빈 줄을 뺀 줄 목록으로 돌려준다."""
    if not Path(path).exists():
        fail(f"{todo}: {path} 파일이 없습니다. 파이프라인 끝에 '> {path}' 로 저장했는지 확인하세요.")
    lines = [ln.strip() for ln in read(path).splitlines() if ln.strip()]
    if not lines:
        fail(f"{todo}: {path} 가 비어 있습니다. 파이프라인을 화면에 먼저 출력해 보며 한 단계씩 확인하세요.")
    return lines


log = read("data/delivery.log").splitlines()
orders = list(csv.DictReader(read("data/orders.csv").splitlines()))
events = [json.loads(ln) for ln in read("data/events.jsonl").splitlines() if ln.strip()]

# ---- TODO 1: ERROR 줄 수
want1 = sum(1 for ln in log if " ERROR " in ln)
got1 = answer("out/q1.txt", "TODO 1")
if got1 != [str(want1)]:
    hint = ""
    if got1 == [str(sum(1 for ln in log if "status=FAILED" in ln))]:
        hint = " status=FAILED 줄만 센 것 같습니다. ERROR 에는 wms-sync 오류도 있습니다."
    fail(f"TODO 1: ERROR 줄 수가 맞지 않습니다 (제출: {' / '.join(got1)[:40]}). 숫자 하나만 저장해야 합니다.{hint}")

# ---- TODO 2: 실패 상위 3명
cnt = Counter(ln.split("driver=")[1].split()[0] for ln in log if "status=FAILED" in ln)
want2 = [f"{d} {n}" for d, n in cnt.most_common(3)]
got2 = [" ".join(ln.split()) for ln in answer("out/q2.txt", "TODO 2")]
if len(got2) != 3:
    fail(f"TODO 2: 상위 3명만 있어야 하는데 {len(got2)}줄입니다. head -n 3 을 확인하세요.")
if got2 != want2:
    if [" ".join(reversed(g.split())) for g in got2] == want2:
        fail("TODO 2: 칸 순서가 '건수 기사'입니다. awk '{print $2, $1}' 로 '기사 건수' 순서로 바꾸세요.")
    if sorted(got2) == sorted(want2):
        fail("TODO 2: 세 명은 맞지만 순서가 다릅니다. 건수가 많은 순서(sort -rn)로 저장하세요.")
    fail(f"TODO 2: 실패 건수 상위 3명이 맞지 않습니다 (첫 줄 제출: '{got2[0]}'). status=FAILED 줄만 세었는지, uniq -c 앞에 sort 가 있는지 확인하세요.")

# ---- TODO 3: 지역별 금액 합계 (취소 제외)
total: dict[str, int] = defaultdict(int)
for o in orders:
    if o["status"] != "CANCELLED":
        total[o["region"]] += int(o["amount"])
want3 = [f"{r} {v}" for r, v in sorted(total.items(), key=lambda kv: -kv[1])]
got3 = [" ".join(ln.split()) for ln in answer("out/q3.txt", "TODO 3")]
if got3 != want3:
    with_cancel: dict[str, int] = defaultdict(int)
    for o in orders:
        with_cancel[o["region"]] += int(o["amount"])
    if sorted(got3) == sorted(f"{r} {v}" for r, v in with_cancel.items()):
        fail("TODO 3: 취소(CANCELLED) 주문까지 더했습니다. awk 조건에 $8 != \"CANCELLED\" 를 넣으세요.")
    if any(ln.startswith("region") for ln in got3):
        fail("TODO 3: 헤더 줄이 결과에 섞였습니다. awk 조건에 NR > 1 을 넣어 첫 줄을 건너뛰세요.")
    if sorted(got3) == sorted(want3):
        fail("TODO 3: 값은 맞지만 순서가 다릅니다. 합계가 큰 순서(sort -k2 -nr)로 저장하세요.")
    fail(f"TODO 3: 지역별 합계가 맞지 않습니다 (첫 줄 제출: '{got3[0]}'). '지역 합계' 형식인지, 지역은 4번째·금액은 7번째 열인지 확인하세요.")

# ---- TODO 4: 30분 이상 지연된 주문
want4 = sorted(e["order_id"] for e in events if e["type"] == "DELAYED" and e.get("delay_min", 0) >= 30)
got4 = [ln.strip('"') for ln in answer("out/q4.txt", "TODO 4")]
if any(ln.startswith('"') for ln in answer("out/q4.txt", "TODO 4")):
    fail("TODO 4: 주문 번호에 따옴표가 붙어 있습니다. jq 에 -r 옵션을 주세요.")
if got4 != want4:
    if sorted(got4) == want4:
        fail("TODO 4: 주문 번호는 맞지만 오름차순이 아닙니다. 끝에 | sort 를 붙이세요.")
    if set(want4) < set(got4):
        fail("TODO 4: 30분 미만 지연이나 다른 종류의 이벤트가 섞였습니다. select 조건(.delay_min >= 30)을 확인하세요.")
    if set(got4) < set(want4):
        fail("TODO 4: 빠진 주문이 있습니다. 정확히 30분인 지연도 포함입니다(>= 30).")
    fail(f"TODO 4: 주문 번호 목록이 맞지 않습니다 (제출 {len(got4)}건, 정답 {len(want4)}건).")

# ---- TODO 5: 정리한 CSV
raw = read("data/orders.csv").splitlines()
want5 = [ln.replace("/", "-") for ln in raw if "CANCELLED" not in ln]
got5 = answer("out/q5.csv", "TODO 5")
if got5[0] != raw[0]:
    fail("TODO 5: 첫 줄은 원본과 같은 헤더여야 합니다.")
if any("CANCELLED" in ln for ln in got5):
    fail("TODO 5: 취소(CANCELLED)된 주문 줄이 남아 있습니다. grep -v 또는 sed '/CANCELLED/d' 를 쓰세요.")
if any("/" in ln for ln in got5):
    fail("TODO 5: 날짜에 / 가 남아 있습니다. sed 치환 끝에 g 를 붙였는지 확인하세요 (s|/|-|g).")
if got5 != want5:
    fail(f"TODO 5: 내용이 맞지 않습니다 (제출 {len(got5)}줄, 정답 {len(want5)}줄). 날짜와 취소 줄 외에는 바꾸지 마세요.")

ok()
