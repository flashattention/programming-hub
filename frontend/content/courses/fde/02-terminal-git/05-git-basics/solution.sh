#!/usr/bin/env bash
# 과제: 엉망이 된 저장소 바로잡기
#
# 한빛물류 배송비 계산 도구 저장소(report-tools)를 넘겨받았습니다. 상태가 좋지 않습니다.
#   - routes.csv 가 실수로 덮어써졌다 (아직 add 하지 않음)
#   - 비밀 파일 secrets.env 가 스테이징되어 있다 (git add . 의 흔한 사고)
#   - 두 번째 커밋 "배송비 계산 변경"에 버그가 있다: 10kg 서울 배송비가 5000원이어야 하는데 3200원이 나온다
#   - CHANGELOG.md 는 써 놓고 커밋하지 않았다
#
# 아래 "준비" 구역이 이 상태의 저장소를 만듭니다(수정하지 마세요). TODO 5개를 채우세요.
# 규칙: 이미 있는 커밋을 지우지 않습니다(git reset --hard 로 과거로 돌아가지 않기). 버그는 git revert 로 되돌립니다.
# 사용할 명령: git status, git restore, git add, git commit -m, git revert --no-edit

# ---- 준비: 문제 상태의 저장소 만들기 (수정하지 마세요) ----
rm -rf report-tools && mkdir report-tools && cd report-tools && git init -q
cat > fee.sh <<'SH'
#!/usr/bin/env bash
# 배송비 계산: fee.sh 지역 무게(kg)
region="$1"; weight="$2"
base=3000
if [[ "$region" == "제주" ]]; then base=6000; fi
echo $(( base + weight * 200 ))
SH
printf 'region,hub\n서울,구로센터\n경기,용인센터\n부산,사상센터\n제주,제주센터\n' > routes.csv
echo "# 한빛물류 배송비 계산 도구" > README.md
git add . && git commit -q -m "배송비 계산 스크립트와 노선표 추가"
sed -i 's/weight \* 200/weight * 20/' fee.sh
git commit -q -am "배송비 계산 변경"
BAD_COMMIT=$(git rev-parse HEAD)          # 버그가 들어간 커밋의 해시 (실제 터미널에서는 git log --oneline 에서 찾아 복사합니다)
echo "사용법: bash fee.sh 지역 무게" >> README.md
git commit -q -am "README 에 사용법 추가"
LAST_COMMIT=$(git rev-parse HEAD)
echo "테스트" > routes.csv                  # 사고 1: 노선표를 덮어썼다
echo "WMS_API_TOKEN=hb-prod-91ac" > secrets.env
git add secrets.env                        # 사고 2: 비밀 파일을 스테이징했다
printf '# 변경 기록\n- 배송비 계산 버그 수정\n' > CHANGELOG.md

echo "넘겨받은 상태:"
git status --short
git log --oneline
echo

# TODO 1: 덮어써진 routes.csv 를 마지막 커밋의 내용으로 되돌리세요. (아직 add 하지 않은 변경 버리기)
git restore routes.csv

# TODO 2: secrets.env 의 스테이징을 취소하세요. 파일은 지우지 않습니다.
git restore --staged secrets.env

# TODO 3: 다시는 실수로 올라가지 않도록 .gitignore 파일에 secrets.env 를 적고, .gitignore 를 커밋하세요.
#         (힌트: echo "…" > .gitignore → git add → git commit -m "메시지")
echo "secrets.env" > .gitignore
git add .gitignore
git commit -q -m "secrets.env 를 무시 목록에 추가"

# TODO 4: 버그가 들어간 커밋($BAD_COMMIT)을 git revert 로 되돌리세요.
#         편집기가 열리지 않도록 --no-edit 옵션을 붙입니다.
git revert --no-edit "$BAD_COMMIT"

# TODO 5: CHANGELOG.md 를 커밋하세요.
git add CHANGELOG.md
git commit -q -m "변경 기록 추가"

# ---- 결과 확인 (채점과 무관, 눈으로 보기 위한 출력) ----
echo "정리 후 상태:"
git status --short
git log --oneline

# ---- 자가 채점 (아래는 수정하지 마세요) ----
fail=0
check() {   # check "설명" 검사명령...  → 검사명령이 성공(종료 코드 0)하면 통과
  local msg="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "  ✅ $msg"; else echo "  ❌ $msg"; fail=1; fi
}
tracked() { git ls-files --error-unmatch "$1"; }       # Git 이 추적하는 파일인가
fee() { bash fee.sh "$1" "$2" 2>/dev/null || true; }

echo
echo "채점 결과"
check "TODO 1: routes.csv 가 마지막 커밋의 내용으로 돌아와야 합니다 (git restore)" git diff --quiet HEAD -- routes.csv
check "TODO 1: routes.csv 는 헤더 포함 5줄이어야 합니다 (지금: $(cat routes.csv 2>/dev/null | wc -l)줄)" test "$(cat routes.csv 2>/dev/null | wc -l)" -eq 5
check "TODO 2: secrets.env 파일 자체는 남아 있어야 합니다 (지우지 말고 스테이징만 취소)" test -f secrets.env
check "TODO 2: secrets.env 는 Git 이 추적하지 않아야 합니다 (git restore --staged)" bash -c '! git ls-files --error-unmatch secrets.env'
check "TODO 2: secrets.env 가 어떤 커밋에도 들어가 있으면 안 됩니다" test -z "$(git log --all --format=%h -- secrets.env 2>/dev/null)"
check "TODO 3: secrets.env 가 .gitignore 로 무시되어야 합니다" git check-ignore -q secrets.env
check "TODO 3: .gitignore 를 커밋해야 합니다" tracked .gitignore
check "TODO 4: 서울 10kg 배송비는 5000 이어야 합니다 (지금: $(fee 서울 10))" test "$(fee 서울 10)" = 5000
check "TODO 4: 제주 5kg 배송비는 7000 이어야 합니다 (지금: $(fee 제주 5))" test "$(fee 제주 5)" = 7000
check "TODO 4: 부산 0kg 배송비는 3000 이어야 합니다" test "$(fee 부산 0)" = 3000
check "TODO 4: git revert 로 만든 'Revert …' 커밋이 있어야 합니다 (파일을 직접 고치지 말고 revert)" \
  bash -c "git log --format=%s | grep -q '^Revert'"
check "TODO 4: 버그 커밋은 이력에 그대로 남아 있어야 합니다 (reset 으로 지우지 않기)" git merge-base --is-ancestor "$BAD_COMMIT" HEAD
check "규칙: 넘겨받은 커밋 3개가 모두 이력에 남아 있어야 합니다" git merge-base --is-ancestor "$LAST_COMMIT" HEAD
check "TODO 4: README.md 의 사용법 줄은 그대로 있어야 합니다 (버그 커밋 '하나만' 되돌리기)" grep -q "사용법" README.md
check "TODO 5: CHANGELOG.md 를 커밋해야 합니다" tracked CHANGELOG.md
check "커밋은 모두 5개 이상이어야 합니다 (지금: $(git rev-list --count HEAD 2>/dev/null)개)" test "$(git rev-list --count HEAD 2>/dev/null)" -ge 5
check "마무리: 작업 폴더가 깨끗해야 합니다 — git status --short 가 비어 있어야 합니다 (지금: $(git status --short 2>/dev/null | tr '\n' ' '))" \
  test -z "$(git status --porcelain 2>/dev/null)"

if [[ $fail -ne 0 ]]; then
  echo
  echo "아직 통과하지 못한 항목이 있습니다. ❌ 표시된 설명을 보고 해당 TODO 를 고쳐 보세요."
  exit 1
fi
echo
echo "✅ 모든 테스트 통과!"
