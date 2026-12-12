#!/usr/bin/env bash
# 예제 2: 심볼릭 링크 — "현재 버전"을 가리키는 바로가기
# 배포할 때마다 날짜 폴더를 만들고, current 링크만 바꿔 끼우는 흔한 배포 구조를 흉내 냅니다.

mkdir -p link_demo && cd link_demo
mkdir -p releases/2026-04-12 releases/2026-04-13
echo "2026-04-12 (배송비 계산 v1)" > releases/2026-04-12/VERSION
echo "2026-04-13 (배송비 계산 v2)" > releases/2026-04-13/VERSION

echo "=== 1) ln -s 대상 링크이름: 심볼릭 링크 만들기 ==="
ln -s releases/2026-04-12 current
ls -l

echo
echo "=== 2) 링크를 통해 읽으면 대상의 내용이 나온다 ==="
cat current/VERSION

echo
echo "=== 3) readlink: 링크가 가리키는 곳(적혀 있는 글자 그대로) ==="
readlink current
echo "최종 절대 경로의 마지막 부분: $(basename "$(realpath current)")"

echo
echo "=== 4) 새 버전으로 전환: ln -sfn 으로 링크만 바꿔 끼운다 ==="
ln -sfn releases/2026-04-13 current
readlink current
cat current/VERSION

echo
echo "=== 5) 문제가 생기면? 링크만 되돌리면 롤백 끝 ==="
ln -sfn releases/2026-04-12 current
cat current/VERSION

echo
echo "=== 6) 대상이 사라지면 '깨진 링크'가 된다 ==="
rm -r releases/2026-04-12
ls -l current
cat current/VERSION
echo "→ 종료 코드: $?"
if [ -L current ] && [ ! -e current ]; then
  echo "current 는 링크이지만(-L) 가리키는 대상이 없습니다(! -e)."
fi

echo
echo "=== 7) 링크를 지워도 대상은 지워지지 않는다 ==="
ln -sfn releases/2026-04-13 current
rm current
ls releases
