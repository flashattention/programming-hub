#!/usr/bin/env bash
# 예제 2: 충돌 — 두 브랜치가 같은 줄을 다르게 고쳤을 때
# 충돌을 일부러 만들고, 읽고, 중단해 보고, 해결합니다.
set -uo pipefail     # 충돌 시 git merge 가 종료 코드 1 을 내므로 이 예제에서는 -e 를 켜지 않습니다

rm -rf notice-templates && mkdir notice-templates && cd notice-templates && git init -q
cat > notice.txt <<'TXT'
제목: 배송 안내
안녕하세요, 한빛물류입니다.
주문하신 상품이 오늘 출발합니다.
문의: 고객센터 1588-0000
TXT
git add . && git commit -q -m "배송 안내 템플릿 추가"

# 성민 대리의 브랜치: 3번째 줄에 도착 예정 안내를 넣었다
git switch -q -c feature/eta-message
sed -i '3s/.*/주문하신 상품이 오늘 출발하며, 내일 오후 도착 예정입니다./' notice.txt
git commit -q -am "도착 예정 안내 추가"

# 그 사이 main: 같은 3번째 줄의 표현을 바꿨다
git switch -q main
sed -i '3s/.*/주문하신 상품이 오늘 오전에 출발했습니다./' notice.txt
git commit -q -am "출발 시각 표현 수정"

echo "=== 1) 갈라진 상태: 두 브랜치가 같은 줄을 다르게 고쳤다 ==="
git log --graph --oneline --all

echo
echo "=== 2) git merge → 충돌 ==="
git merge feature/eta-message
echo "→ 종료 코드: $?"

echo
echo "=== 3) git status: 무엇이 충돌했는지와 다음에 할 일을 알려 준다 ==="
git status --short
echo "(UU = 양쪽 모두 수정해서 충돌한 파일)"

echo
echo "=== 4) 충돌한 파일을 열어 보면: Git 이 양쪽 내용을 표시해 두었다 ==="
cat -n notice.txt

echo
echo "=== 5) 자신이 없으면 중단: git merge --abort → 머지 전으로 완전히 돌아간다 ==="
git merge --abort
git status --short
echo "notice.txt 3번째 줄: $(sed -n '3p' notice.txt)"

echo
echo "=== 6) 다시 머지하고 이번에는 해결한다 ==="
git merge feature/eta-message > /dev/null
# 해결 = 표시(<<<<<<<, =======, >>>>>>>)를 지우고 '최종적으로 있어야 할 내용'으로 파일을 고치는 것.
# 여기서는 양쪽의 의도(오전에 출발했다 + 내일 오후 도착)를 모두 살린 문장으로 파일 전체를 다시 씁니다.
cat > notice.txt <<'TXT'
제목: 배송 안내
안녕하세요, 한빛물류입니다.
주문하신 상품이 오늘 오전에 출발했으며, 내일 오후 도착 예정입니다.
문의: 고객센터 1588-0000
TXT
echo "충돌 표시가 남아 있는 줄 수: $(grep -cE '^(<<<<<<<|=======|>>>>>>>)' notice.txt || true)"

echo
echo "=== 7) git add 로 '해결했다'고 표시하고, git commit 으로 머지를 마무리 ==="
git add notice.txt
git commit -q --no-edit
git log --graph --oneline --all
echo
cat notice.txt

echo
echo "=== 8) 한쪽을 통째로 택하는 지름길: git checkout --ours / --theirs 파일 ==="
echo "(--ours = 지금 서 있는 브랜치 쪽, --theirs = 머지해 오는 브랜치 쪽. 두 변경 중 하나를 버려도 될 때만 씁니다)"
