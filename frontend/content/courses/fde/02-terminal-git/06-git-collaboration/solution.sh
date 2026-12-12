#!/usr/bin/env bash
# 과제: 한빛물류 안내 문자 템플릿 저장소에서 브랜치 작업 합치기
#
# 저장소 work 에는 main 과 동료가 만든 브랜치 두 개가 있습니다.
#   fix/contact-typo      README 의 오타 수정 (main 과 겹치지 않음)
#   feature/eta-message   templates/notice.txt 3번째 줄에 도착 예정 안내 추가
# 그런데 main 에서도 그 3번째 줄을 고친 커밋이 있어서, feature/eta-message 를 머지하면 충돌이 납니다.
#
# 아래 "준비" 구역이 원격(origin.git)과 작업 저장소(work)를 만듭니다(수정하지 마세요). TODO 5개를 채우세요.
# 사용할 명령: git switch (-c), git add, git commit -m, git merge --no-edit, git commit --no-edit, git branch -d, git push
# 주의: 스크립트에서는 편집기가 열리면 안 되므로 머지에는 --no-edit, 커밋에는 -m 또는 --no-edit 을 붙입니다.

# ---- 준비: 원격 저장소와 작업 저장소 만들기 (수정하지 마세요) ----
rm -rf origin.git work
git init -q --bare origin.git
git clone -q origin.git work 2> /dev/null
cd work
mkdir templates
cat > templates/notice.txt <<'TXT'
제목: 배송 안내
안녕하세요, 한빛물류입니다.
주문하신 상품이 오늘 출발합니다.
문의: 고객센터 1588-0000
TXT
printf '서울\n경기\n부산\n' > regions.txt
printf '# 안내 문자 템플릿\n문의는 고객샌터로 연락 바랍니다.\n' > README.md
git add . && git commit -q -m "안내 템플릿과 지역 목록 추가"
git push -q -u origin main

git switch -q -c fix/contact-typo
sed -i 's/고객샌터/고객센터/' README.md
git commit -q -am "README 오타 수정"
TYPO_TIP=$(git rev-parse HEAD)

git switch -q main
git switch -q -c feature/eta-message
sed -i '3s/.*/주문하신 상품이 오늘 출발하며, 내일 오후 도착 예정입니다./' templates/notice.txt
git commit -q -am "도착 예정 안내 추가"
ETA_TIP=$(git rev-parse HEAD)

git switch -q main
sed -i '3s/.*/주문하신 상품이 오늘 오전에 출발했습니다./' templates/notice.txt
git commit -q -am "출발 시각 표현 수정"

echo "넘겨받은 상태:"
git log --graph --oneline --all
echo

# TODO 1: main 에서 새 브랜치 feature/add-jeju 를 만들어 이동하고, regions.txt 끝에 "제주" 한 줄을 추가해 커밋하세요.
#         그다음 main 으로 돌아오세요.
git switch -q -c feature/add-jeju
echo "제주" >> regions.txt
git add regions.txt
git commit -q -m "제주 지역 추가"
git switch -q main

# TODO 2: fix/contact-typo 브랜치를 main 에 머지하세요. (충돌 없음)
git merge -q --no-edit fix/contact-typo

# TODO 3: feature/eta-message 브랜치를 main 에 머지하세요. templates/notice.txt 에서 충돌이 납니다.
#         3번째 줄이 아래 문장이 되도록 파일을 고치고(충돌 표시는 모두 지우고, 나머지 3줄은 그대로), 머지를 마무리하세요.
#             주문하신 상품이 오늘 오전에 출발했으며, 내일 오후 도착 예정입니다.
#         (힌트: cat > templates/notice.txt <<'TXT' … TXT 로 파일 전체를 다시 쓰고 → git add → git commit --no-edit)
git merge --no-edit feature/eta-message
cat > templates/notice.txt <<'TXT'
제목: 배송 안내
안녕하세요, 한빛물류입니다.
주문하신 상품이 오늘 오전에 출발했으며, 내일 오후 도착 예정입니다.
문의: 고객센터 1588-0000
TXT
git add templates/notice.txt
git commit -q --no-edit

# TODO 4: TODO 1 에서 만든 feature/add-jeju 브랜치를 main 에 머지하세요.
git merge -q --no-edit feature/add-jeju

# TODO 5: 머지가 끝난 fix/contact-typo 브랜치를 지우고, main 을 원격 저장소 origin 에 push 하세요.
git branch -q -d fix/contact-typo
git push -q origin main

# ---- 결과 확인 (채점과 무관, 눈으로 보기 위한 출력) ----
echo
echo "작업 후 이력:"
git log --graph --oneline --all

# ---- 자가 채점 (아래는 수정하지 마세요) ----
fail=0
check() {   # check "설명" 검사명령...  → 검사명령이 성공(종료 코드 0)하면 통과
  local msg="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "  ✅ $msg"; else echo "  ❌ $msg"; fail=1; fi
}
merged() { git merge-base --is-ancestor "$1" main; }            # 그 커밋이 main 의 이력에 들어 있는가
line() { sed -n "$1p" "$2" 2>/dev/null; }                        # 파일의 N번째 줄
on_branch() { git show "$1" 2>/dev/null; }                       # 브랜치:파일 의 내용
NOTICE=templates/notice.txt

echo
echo "채점 결과"
check "TODO 1: feature/add-jeju 브랜치가 있어야 합니다 (git switch -c)" git rev-parse --verify --quiet refs/heads/feature/add-jeju
check "TODO 1: feature/add-jeju 의 regions.txt 마지막 줄은 '제주' 여야 합니다 (지금: '$(on_branch feature/add-jeju:regions.txt | tail -n 1)')" \
  test "$(on_branch feature/add-jeju:regions.txt | tail -n 1)" = "제주"
check "TODO 1: feature/add-jeju 에서 regions.txt 는 4줄이어야 합니다 (기존 3줄 + 제주)" \
  test "$(on_branch feature/add-jeju:regions.txt | wc -l)" -eq 4
check "TODO 2: fix/contact-typo 의 커밋이 main 에 머지되어야 합니다" merged "$TYPO_TIP"
check "TODO 2: main 의 README.md 에 '고객센터' 가 있어야 합니다" grep -q "고객센터" README.md
check "TODO 3: feature/eta-message 의 커밋이 main 에 머지되어야 합니다" merged "$ETA_TIP"
check "TODO 3: 머지가 끝나 있어야 합니다 (충돌 해결 후 git add → git commit --no-edit)" test ! -e .git/MERGE_HEAD
check "TODO 3: notice.txt 에 충돌 표시(<<<<<<<, =======, >>>>>>>)가 남아 있으면 안 됩니다" \
  bash -c "! grep -qE '^(<<<<<<<|=======|>>>>>>>)' $NOTICE"
check "TODO 3: notice.txt 3번째 줄은 양쪽 의도를 합친 문장이어야 합니다 (지금: '$(line 3 $NOTICE)')" \
  test "$(line 3 $NOTICE)" = "주문하신 상품이 오늘 오전에 출발했으며, 내일 오후 도착 예정입니다."
check "TODO 3: notice.txt 는 4줄이고 나머지 줄은 그대로여야 합니다" \
  test "$(cat $NOTICE | wc -l)-$(line 1 $NOTICE)-$(line 2 $NOTICE)-$(line 4 $NOTICE)" = "4-제목: 배송 안내-안녕하세요, 한빛물류입니다.-문의: 고객센터 1588-0000"
check "TODO 4: feature/add-jeju 가 main 에 머지되어야 합니다" merged feature/add-jeju
check "TODO 4: main 의 regions.txt 는 서울·경기·부산·제주 4줄이어야 합니다 (지금: $(tr '\n' ' ' < regions.txt))" \
  test "$(tr '\n' ' ' < regions.txt)" = "서울 경기 부산 제주 "
check "TODO 5: 머지가 끝난 fix/contact-typo 브랜치를 지워야 합니다 (git branch -d)" \
  bash -c "! git rev-parse --verify --quiet refs/heads/fix/contact-typo"
check "TODO 5: 원격(origin)의 main 이 내 main 과 같아야 합니다 (git push)" \
  test "$(git -C ../origin.git rev-parse main 2>/dev/null)" = "$(git rev-parse main)"
check "마무리: 지금 서 있는 브랜치는 main 이어야 합니다 (지금: $(git branch --show-current))" test "$(git branch --show-current)" = main
check "마무리: 작업 폴더가 깨끗해야 합니다 (지금: $(git status --short | tr '\n' ' '))" test -z "$(git status --porcelain)"

if [[ $fail -ne 0 ]]; then
  echo
  echo "아직 통과하지 못한 항목이 있습니다. ❌ 표시된 설명을 보고 해당 TODO 를 고쳐 보세요."
  exit 1
fi
echo
echo "✅ 모든 테스트 통과!"
