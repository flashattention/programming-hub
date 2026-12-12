#!/usr/bin/env bash
# 예제 1: 브랜치와 머지 — fast-forward 와 머지 커밋
# 고객 안내 문자 템플릿 저장소에서 두 가지 작업을 브랜치로 나눠 진행하고 합칩니다.
set -euo pipefail

rm -rf notice-templates && mkdir notice-templates && cd notice-templates && git init -q
printf '안녕하세요, 한빛물류입니다.\n주문하신 상품이 오늘 출발합니다.\n' > notice.txt
printf '서울\n경기\n부산\n' > regions.txt
git add . && git commit -q -m "안내 문구와 지역 목록 추가"
graph() { git log --graph --oneline --all --decorate; }

echo "=== 1) 브랜치는 커밋을 가리키는 이름표: 지금은 main 하나 ==="
git branch
graph

echo
echo "=== 2) git switch -c: 새 브랜치를 만들고 그쪽으로 이동 ==="
git switch -q -c feature/add-jeju
git branch
echo "(* 가 지금 서 있는 브랜치 = HEAD)"

echo
echo "=== 3) 브랜치에서 커밋하면 그 이름표만 앞으로 나간다 ==="
echo "제주" >> regions.txt
git commit -q -am "제주 지역 추가"
graph
echo "main 의 regions.txt 는 아직 $(git show main:regions.txt | wc -l)줄, 이 브랜치는 $(wc -l < regions.txt)줄"

echo
echo "=== 4) main 으로 돌아가면 작업 폴더의 파일도 main 의 모습으로 바뀐다 ==="
git switch -q main
echo "regions.txt: $(tr '\n' ' ' < regions.txt)"

echo
echo "=== 5) fast-forward 머지: main 이 그동안 움직이지 않았다면 이름표만 앞으로 옮긴다 ==="
git merge feature/add-jeju
graph
echo "(새 커밋이 생기지 않았다. main 과 feature/add-jeju 가 같은 커밋을 가리킨다)"

echo
echo "=== 6) 이번에는 양쪽이 모두 움직인 경우 ==="
git switch -q -c feature/eta
echo "도착 예정 시각은 문자로 다시 안내드립니다." >> notice.txt
git commit -q -am "도착 예정 안내 문구 추가"
git switch -q main
echo "인천" >> regions.txt
git commit -q -am "인천 지역 추가"
graph

echo
echo "=== 7) 머지 커밋: 갈라진 두 이력을 잇는, 부모가 둘인 커밋 ==="
git merge --no-edit feature/eta
graph
echo "머지 커밋의 부모 수: $(git cat-file -p HEAD | grep -c '^parent')"

echo
echo "=== 8) 합쳐진 결과: 서로 다른 파일을 고쳤으므로 충돌 없이 둘 다 반영 ==="
echo "regions.txt: $(tr '\n' ' ' < regions.txt)"
echo "notice.txt 마지막 줄: $(tail -n 1 notice.txt)"

echo
echo "=== 9) 머지가 끝난 브랜치는 지운다 (이름표만 사라지고 커밋은 남는다) ==="
git branch -d feature/add-jeju feature/eta
git branch
