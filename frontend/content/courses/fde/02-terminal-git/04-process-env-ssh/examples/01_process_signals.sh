#!/usr/bin/env bash
# 예제 1: 프로세스 — 실행하고, 지켜보고, 멈추기
# 오래 걸리는 작업(WMS 동기화)을 sleep 으로 흉내 내어 백그라운드 실행과 신호를 연습합니다.

echo "=== 1) 이 스크립트도 프로세스다: \$\$ 는 내 PID ==="
echo "내 PID: $$"
ps -o pid,ppid,stat,comm -p $$

echo
echo "=== 2) & : 백그라운드로 실행하고 바로 다음 줄로 넘어간다 ==="
sleep 30 > /dev/null 2>&1 &      # 30초짜리 '동기화 작업'
SYNC_PID=$!                      # $! 는 방금 백그라운드로 보낸 프로세스의 PID
echo "동기화 작업 시작 (PID $SYNC_PID). 기다리지 않고 계속 진행합니다."

echo
echo "=== 3) ps: 실행 중인 프로세스 확인 ==="
ps -o pid,ppid,stat,etime,comm -p "$SYNC_PID"
echo "(ppid 가 위의 '내 PID' 와 같다 = 이 스크립트가 부모)"

echo
echo "=== 4) kill -0: 신호는 보내지 않고 '살아 있는지'만 확인 ==="
if kill -0 "$SYNC_PID" 2>/dev/null; then echo "PID $SYNC_PID: 실행 중"; fi

echo
echo "=== 5) kill: 종료 요청(SIGTERM)을 보낸다 ==="
kill "$SYNC_PID"
wait "$SYNC_PID" 2>/dev/null     # wait: 자식이 끝날 때까지 기다리고 종료 코드를 받는다
echo "종료 코드: $?  (128 + 15 = 143 → 15번 신호 SIGTERM 으로 끝났다는 뜻)"
if ! kill -0 "$SYNC_PID" 2>/dev/null; then echo "PID $SYNC_PID: 이제 없음"; fi

echo
echo "=== 6) 신호를 받으면 뒷정리하는 작업 (trap) ==="
cat > worker.sh <<'WORKER'
#!/usr/bin/env bash
# 임시 파일을 만들고 일하다가, 종료 신호를 받으면 정리하고 끝낸다
touch worker.lock
cleanup() { echo "  [worker] 종료 요청 받음 → worker.lock 삭제 후 종료"; rm -f worker.lock; exit 0; }
trap cleanup TERM
echo "  [worker] 작업 시작 (lock 파일 생성)"
while true; do sleep 0.1; done
WORKER
bash worker.sh &
WORKER_PID=$!
sleep 0.5
echo "lock 파일 있음? $(ls worker.lock 2>/dev/null || echo 없음)"
kill "$WORKER_PID"               # SIGTERM: 정리할 기회를 준다
wait "$WORKER_PID"
echo "worker 종료 코드: $?  / lock 파일 있음? $(ls worker.lock 2>/dev/null || echo 없음)"

echo
echo "=== 7) kill -9 (SIGKILL): 정리할 기회 없이 즉시 종료 → lock 파일이 남는다 ==="
bash worker.sh &
WORKER_PID=$!
sleep 0.5
kill -9 "$WORKER_PID"
wait "$WORKER_PID" 2>/dev/null
echo "worker 종료 코드: $?  (128 + 9 = 137) / lock 파일 있음? $(ls worker.lock 2>/dev/null || echo 없음)"
echo "→ 그래서 kill -9 는 마지막 수단입니다."
rm -f worker.lock

echo
echo "=== 8) 종료 코드로 다음 행동 정하기: && (성공하면) 와 || (실패하면) ==="
grep -q "status=FAILED" data/delivery_2026-04-13.log && echo "4/13: 실패 건 있음 → 운영팀에 알림"
grep -q "status=RETURNED" data/delivery_2026-04-13.log || echo "4/13: 반송 건 없음"
