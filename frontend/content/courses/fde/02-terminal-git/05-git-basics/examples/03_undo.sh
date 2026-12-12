#!/usr/bin/env bash
# 예제 3: 되돌리기 — restore, commit --amend, reset, revert
# 상황마다 알맞은 되돌리기 방법이 다릅니다. 여섯 가지 상황을 차례로 겪어 봅니다.
set -euo pipefail

rm -rf report-tools && mkdir report-tools && cd report-tools && git init -q
printf 'base=3000\nper_kg=200\n' > fee.conf
git add fee.conf && git commit -q -m "배송비 설정 추가"
show() { echo "    fee.conf: $(tr '\n' ' ' < fee.conf)| 상태: $(git status --short | tr '\n' ' ')| 커밋 수: $(git rev-list --count HEAD)"; }

echo "=== 상황 1) 파일을 잘못 고쳤다 (아직 add 전) → git restore 파일 ==="
echo "per_kg=2" > fee.conf
show
git restore fee.conf
show

echo
echo "=== 상황 2) 잘못된 파일을 add 했다 → git restore --staged 파일 (파일 내용은 그대로) ==="
echo "TOKEN=secret" > secrets.env
git add secrets.env
show
git restore --staged secrets.env
show
rm secrets.env

echo
echo "=== 상황 3) 방금 한 커밋의 메시지가 틀렸다 → git commit --amend ==="
echo "jeju_extra=3000" >> fee.conf
git add fee.conf && git commit -q -m "제쥬 추가 요금"
git log --oneline -n 1
git commit -q --amend -m "제주 추가 요금 설정"
git log --oneline -n 1
echo "    (해시가 바뀌었다 = 고친 것이 아니라 새 커밋으로 교체한 것)"

echo
echo "=== 상황 4) 방금 한 커밋을 취소하고 다시 나누고 싶다 → git reset --soft HEAD~1 ==="
echo "island_extra=5000" >> fee.conf
git add fee.conf && git commit -q -m "임시"
show
git reset -q --soft HEAD~1
show
echo "    (커밋만 사라지고 변경은 스테이징된 채 남아 있다)"
git commit -q -m "도서 지역 추가 요금 설정"

echo
echo "=== 상황 5) 최근 커밋을 변경까지 통째로 버린다 → git reset --hard HEAD~1 (위험) ==="
echo "per_kg=99999" > fee.conf
git add fee.conf && git commit -q -m "잘못된 실험"
show
git reset -q --hard HEAD~1
show
echo "    (커밋도, 파일의 변경도 사라졌다)"

echo
echo "=== 상황 6) 이미 공유한 커밋에 버그가 있다 → git revert (이력을 지우지 않고 반대 커밋을 추가) ==="
sed -i 's/per_kg=200/per_kg=20/' fee.conf
git add fee.conf && git commit -q -m "kg당 요금 조정"
BAD=$(git rev-parse HEAD)
echo "memo" > memo.txt && git add memo.txt && git commit -q -m "메모 추가"
show
git revert --no-edit "$BAD" > /dev/null
show
git log --oneline
echo "    (버그 커밋과 그 뒤의 커밋이 이력에 그대로 있고, 맨 위에 Revert 커밋이 추가되었다)"

echo
echo "=== 안전망) git reflog: HEAD 가 거쳐 간 모든 곳 — reset --hard 로 '사라진' 커밋도 여기 있다 ==="
git reflog --format='%h %gs' | head -n 6
LOST=$(git reflog --format='%h %gs' | grep "잘못된 실험" | head -n 1 | cut -d' ' -f1)
echo "    '잘못된 실험' 커밋 $LOST 의 내용은 아직 꺼낼 수 있다: $(git show "$LOST":fee.conf | tr '\n' ' ')"
