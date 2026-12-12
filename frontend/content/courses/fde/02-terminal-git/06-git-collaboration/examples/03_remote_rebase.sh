#!/usr/bin/env bash
# 예제 3: 원격 저장소, push 거절, fetch 와 rebase
# 네트워크 없이 연습하기 위해 폴더 하나(origin.git)를 '서버의 저장소'로 삼습니다.
# 나(fde)와 동료(성민)가 각자 복제해 작업하는 상황을 재현합니다.
set -uo pipefail

rm -rf origin.git me seongmin
git init -q --bare origin.git                      # --bare: 작업 폴더 없이 이력만 가진 '서버용' 저장소

echo "=== 1) 내가 복제(clone)해서 첫 커밋을 올린다 ==="
git clone -q origin.git me 2> /dev/null
cd me
printf '서울\n경기\n' > regions.txt
git add . && git commit -q -m "지역 목록 추가"
git push -q -u origin main                         # -u: 내 main 과 origin 의 main 을 짝지어 둔다
git remote -v | head -n 1
git log --oneline --decorate
cd ..

echo
echo "=== 2) 동료가 복제해서 작업하고 먼저 올린다 ==="
git clone -q origin.git seongmin
cd seongmin
echo "부산" >> regions.txt
git commit -q -am "부산 지역 추가"
git push -q origin main
echo "동료가 push 완료: $(git log --oneline -n 1)"
cd ..

echo
echo "=== 3) 나는 그 사실을 모르고 브랜치에서 작업한다 ==="
cd me
git switch -q -c feature/hub-list
printf '구로센터\n용인센터\n' > hubs.txt
git add . && git commit -q -m "허브 목록 추가"
echo "내 저장소가 아는 origin/main: $(git log --oneline -n 1 origin/main)  ← 아직 옛날 정보"

echo
echo "=== 4) git fetch: 서버의 새 커밋을 가져오되 내 브랜치는 건드리지 않는다 ==="
git fetch -q origin
echo "fetch 후 origin/main:        $(git log --oneline -n 1 origin/main)"
git log --graph --oneline --all

echo
echo "=== 5) git rebase origin/main: 내 커밋을 최신 main '뒤에' 다시 쌓는다 ==="
BEFORE=$(git rev-parse --short HEAD)
git rebase -q origin/main
AFTER=$(git rev-parse --short HEAD)
git log --graph --oneline --all
echo "내 커밋의 해시: $BEFORE → $AFTER  (내용은 같지만 부모가 바뀌어 새 커밋이 되었다)"

echo
echo "=== 6) 브랜치를 올린다 → 이 다음에 GitHub 등에서 PR 을 연다 ==="
git push -q -u origin feature/hub-list 2> /dev/null
git branch -r

echo
echo "=== 7) (PR 승인 후 머지된 것을 흉내) main 에 반영하고 올린다 ==="
git switch -q main
git pull -q                                        # pull = fetch + 합치기. 동료의 '부산' 커밋을 받아 온다
git merge -q feature/hub-list                      # rebase 해 두었으므로 fast-forward
git push -q origin main
git log --graph --oneline
cd ..

echo
echo "=== 8) push 거절: 서버에 내가 모르는 커밋이 있으면 올릴 수 없다 ==="
cd seongmin
echo "대전" >> regions.txt
git commit -q -am "대전 지역 추가"
git push origin main 2>&1 | grep -E "rejected|hint: Updates" | sed 's/^/    /'
echo "→ 강제로 밀어 넣지 않는다. 먼저 받아 온다:"
git pull -q --rebase
git push -q origin main
git log --graph --oneline
echo "서버(origin.git)의 main: $(git -C ../origin.git log --oneline -n 1 main)"
