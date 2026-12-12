#!/usr/bin/env bash
# 예제 1: 첫 저장소, 첫 커밋 — 작업 폴더 → 스테이징 → 커밋
# 한빛물류 리포트 스크립트를 담을 저장소를 처음부터 만들어 봅니다.
set -euo pipefail

rm -rf report-tools && mkdir report-tools && cd report-tools

echo "=== 1) git init: 이 폴더를 저장소로 만든다 (.git 폴더가 생긴다) ==="
git init -q
ls -a

echo
echo "=== 2) 파일을 만들고 git status 로 상태 보기 ==="
cat > count_failed.sh <<'SH'
#!/usr/bin/env bash
grep -c "status=FAILED" "$1" || true
SH
echo "# 한빛물류 리포트 도구" > README.md
echo "WMS_API_TOKEN=hb-stg-7f3a91c2" > .env
git status --short
echo "(?? = Git 이 아직 추적하지 않는 새 파일)"

echo
echo "=== 3) .gitignore: 저장소에 넣지 않을 파일 정하기 ==="
cat > .gitignore <<'IGN'
.env
out/
*.log
IGN
git status --short
echo "(.env 가 목록에서 사라졌다 = 무시된다)"

echo
echo "=== 4) git add: 다음 커밋에 넣을 것을 스테이징 영역에 올린다 ==="
git add README.md .gitignore
git status --short
echo "(A = 스테이징됨,  ?? = 아직 올리지 않음)"

echo
echo "=== 5) git commit: 스테이징된 내용으로 스냅샷을 만든다 ==="
git commit -q -m "README 와 .gitignore 추가"
git log --oneline

echo
echo "=== 6) 두 번째 커밋 ==="
git add count_failed.sh
git commit -q -m "실패 건수 집계 스크립트 추가"
git log --oneline

echo
echo "=== 7) 커밋 하나를 열어 보면: 스냅샷(tree) + 부모(parent) + 작성자 + 메시지 ==="
git cat-file -p HEAD | sed 's/^\(author\|committer\) \(.*\) [0-9]* +.*$/\1 \2/'

echo
echo "=== 8) 첫 커밋에는 parent 줄이 없다 (이력의 시작점) ==="
git cat-file -p HEAD~1 | grep -c '^parent' || true

echo
echo "=== 9) 커밋이 담고 있는 스냅샷: 그 시점의 '모든' 파일 목록 ==="
git ls-tree --name-only HEAD

echo
echo "=== 10) 내용이 한 글자만 달라도 해시가 달라진다 ==="
echo "포장박스" | git hash-object --stdin
echo "포장박스!" | git hash-object --stdin

echo
echo "=== 11) HEAD 와 브랜치는 커밋을 가리키는 이름표 ==="
echo "HEAD → $(git symbolic-ref --short HEAD) → $(git rev-parse --short HEAD)"
