#!/usr/bin/env bash
# 과제: 한빛물류가 보낸 inbox 폴더 정리하기
#
# 운영팀이 주문 파일·배송 로그·계약 문서·임시 메모를 inbox 폴더 하나에 뒤섞어 보냈습니다.
# 분석을 시작하기 전에 아래 구조의 workspace 로 정리하세요. (inbox 의 주문 CSV 는 원본을 남깁니다)
#
#   workspace/
#     raw/orders_0412.csv, raw/orders_0413.csv     ← inbox 의 주문 CSV 사본
#     logs/2026-04-12.log                          ← inbox/delivery_0412.log 를 옮기고 이름 변경
#     archive/contracts/sla.txt, contact.txt       ← inbox/contracts 폴더 통째로 복사
#     header.txt                                   ← orders_0412.csv 의 첫 줄(헤더)만 담은 파일
#
# 각 TODO 아래에 명령을 채우세요. 사용할 명령: mkdir, cp, mv, rm, head, 그리고 > (출력을 파일로 저장)
# 이 파일은 강의 폴더(inbox 가 보이는 위치)에서 실행됩니다. 경로는 상대 경로로 쓰면 됩니다.

# TODO 1: workspace 아래에 raw, logs, archive 폴더를 만드세요. (mkdir -p)
mkdir -p workspace/raw workspace/logs workspace/archive

# TODO 2: inbox 의 주문 CSV 두 개(orders_로 시작하는 .csv)를 workspace/raw/ 로 "복사"하세요. (와일드카드 *)
cp inbox/orders_*.csv workspace/raw/

# TODO 3: inbox/delivery_0412.log 를 workspace/logs/2026-04-12.log 로 "옮기세요". (mv 한 번으로 이동 + 이름 변경)
mv inbox/delivery_0412.log workspace/logs/2026-04-12.log

# TODO 4: 임시 메모 inbox/tmp_notes.txt 를 삭제하세요.
rm inbox/tmp_notes.txt

# TODO 5: inbox/contracts 폴더를 통째로 workspace/archive/ 아래에 복사하세요. (결과: workspace/archive/contracts/…)
cp -r inbox/contracts workspace/archive/

# TODO 6: inbox/orders_0412.csv 의 첫 줄만 workspace/header.txt 에 저장하세요. (head -n 1 과 >)
head -n 1 inbox/orders_0412.csv > workspace/header.txt

# 정리 결과 확인 (채점과 무관, 눈으로 보기 위한 출력)
echo "현재 폴더 구조:"
ls -R workspace 2>/dev/null || echo "(workspace 가 아직 없습니다)"

# ---- 자가 채점 (아래는 수정하지 마세요) ----
fail=0
check() {   # check "설명" 검사명령...  → 검사명령이 성공(종료 코드 0)하면 통과
  local msg="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "  ✅ $msg"; else echo "  ❌ $msg"; fail=1; fi
}
same() { diff -q "$1" "$2"; }   # 두 파일 내용이 같은가

echo
echo "채점 결과"
check "workspace/raw, workspace/logs, workspace/archive 폴더가 있어야 합니다 (mkdir -p)" \
  test -d workspace/raw -a -d workspace/logs -a -d workspace/archive
check "workspace/raw/orders_0412.csv 가 원본과 같은 내용이어야 합니다 (cp)" same inbox/orders_0412.csv workspace/raw/orders_0412.csv
check "workspace/raw/orders_0413.csv 가 원본과 같은 내용이어야 합니다 (cp)" same inbox/orders_0413.csv workspace/raw/orders_0413.csv
check "주문 CSV 원본은 inbox 에 남아 있어야 합니다 (mv 가 아니라 cp)" test -f inbox/orders_0412.csv -a -f inbox/orders_0413.csv
check "workspace/raw 에는 주문 CSV 2개만 있어야 합니다" test "$(ls workspace/raw 2>/dev/null | wc -l)" -eq 2
check "workspace/logs/2026-04-12.log 가 있어야 합니다 (mv 로 옮기며 이름 변경)" test -f workspace/logs/2026-04-12.log
check "옮긴 로그는 12줄이어야 합니다 (내용이 바뀌면 안 됩니다)" test "$(cat workspace/logs/2026-04-12.log 2>/dev/null | wc -l)" -eq 12
check "inbox/delivery_0412.log 는 더 이상 없어야 합니다 (복사가 아니라 이동)" test ! -e inbox/delivery_0412.log
check "inbox/tmp_notes.txt 를 삭제해야 합니다 (rm)" test ! -e inbox/tmp_notes.txt
check "workspace/archive/contracts/sla.txt 가 원본과 같아야 합니다 (cp -r)" same inbox/contracts/sla.txt workspace/archive/contracts/sla.txt
check "workspace/archive/contracts/contact.txt 가 원본과 같아야 합니다 (cp -r)" same inbox/contracts/contact.txt workspace/archive/contracts/contact.txt
check "workspace/header.txt 는 한 줄이어야 합니다 (head -n 1 … > 파일)" test "$(cat workspace/header.txt 2>/dev/null | wc -l)" -eq 1
check "workspace/header.txt 의 내용은 CSV 헤더여야 합니다" \
  test "$(cat workspace/header.txt 2>/dev/null)" = "order_id,order_date,customer,region,item,qty,amount,status"

if [[ $fail -ne 0 ]]; then
  echo
  echo "아직 통과하지 못한 항목이 있습니다. ❌ 표시된 설명을 보고 해당 TODO 를 고쳐 보세요."
  exit 1
fi
echo
echo "✅ 모든 테스트 통과!"
