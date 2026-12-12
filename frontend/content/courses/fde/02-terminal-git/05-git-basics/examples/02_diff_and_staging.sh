#!/usr/bin/env bash
# 예제 2: 무엇이 바뀌었나 — git diff 의 세 가지 비교와 log 읽기
set -euo pipefail

rm -rf report-tools && mkdir report-tools && cd report-tools && git init -q
cat > routes.csv <<'CSV'
region,hub
서울,구로센터
경기,용인센터
부산,사상센터
CSV
git add routes.csv && git commit -q -m "노선표 추가"

echo "=== 1) 파일 두 군데를 고친다: 한 줄 수정, 한 줄 추가 ==="
sed -i 's/용인센터/이천센터/' routes.csv
echo "대전,유성센터" >> routes.csv
git status --short
echo "( M = 고쳤지만 아직 스테이징하지 않음)"

echo
echo "=== 2) git diff: 작업 폴더 vs 스테이징 (아직 add 하지 않은 변경) ==="
git diff

echo "=== 3) git add 후에는 git diff 가 비어 있다 ==="
git add routes.csv
echo "git diff 줄 수: $(git diff | wc -l)"

echo
echo "=== 4) git diff --staged: 스테이징 vs 마지막 커밋 (커밋하면 들어갈 내용) ==="
git diff --staged --stat

echo
echo "=== 5) add 한 뒤에 또 고치면? 같은 파일이 두 영역에 걸친다 ==="
echo "인천,남동센터" >> routes.csv
git status --short
echo "(MM = 왼쪽 M 은 스테이징된 변경, 오른쪽 M 은 그 뒤에 또 고친 변경)"
echo "지금 커밋하면 들어가는 줄: $(git diff --staged | grep -c '^+[^+]') 줄 추가 / 아직 안 들어가는 줄: $(git diff | grep -c '^+[^+]') 줄"

echo
echo "=== 6) 커밋은 스테이징된 것만 담는다 ==="
git commit -q -m "경기 허브 변경, 대전 노선 추가"
git status --short
git add routes.csv && git commit -q -m "인천 노선 추가"

echo
echo "=== 7) git log: 이력 보기 ==="
git log --oneline
echo "--- --stat: 커밋마다 바뀐 파일과 줄 수"
git log --stat --format='%h %s' -n 2

echo
echo "=== 8) 커밋끼리 비교: HEAD~2 (두 단계 전) 와 HEAD ==="
git diff HEAD~2 HEAD

echo "=== 9) git show: 커밋 하나의 내용 ==="
git show --format='%h %s (%an)' HEAD~1

echo "=== 10) 특정 파일의 이력만 ==="
git log --oneline -- routes.csv
