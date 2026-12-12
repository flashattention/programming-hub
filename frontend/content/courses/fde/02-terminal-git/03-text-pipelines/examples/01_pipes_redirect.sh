#!/usr/bin/env bash
# 예제 1: 파이프(|)와 리다이렉션(>, >>, 2>, <)
# data/delivery.log: 한빛물류의 2026-04-13 하루치 배송 로그 (66줄)

LOG=data/delivery.log
mkdir -p out

echo "=== 1) 파이프 없이: 파일의 앞 3줄 ==="
head -n 3 "$LOG"

echo
echo "=== 2) 파이프 |: 앞 명령의 출력이 뒤 명령의 입력이 된다 ==="
echo "--- cat | wc -l  (전체 줄 수)"
cat "$LOG" | wc -l
echo "--- head -n 20 | tail -n 2  (19~20번째 줄만)"
head -n 20 "$LOG" | tail -n 2

echo
echo "=== 3) 세 단계 파이프: ERROR 줄만 → 뒤에서 2줄 → 줄 수 세기는 따로 ==="
grep "ERROR" "$LOG" | tail -n 2
echo "ERROR 줄 수: $(grep "ERROR" "$LOG" | wc -l)"

echo
echo "=== 4) > : 화면 대신 파일로 (덮어쓰기) ==="
grep "ERROR" "$LOG" > out/errors.log
echo "out/errors.log 에 $(wc -l < out/errors.log)줄 저장"

echo
echo "=== 5) >> : 파일 끝에 덧붙이기 ==="
echo "# 1차 기록" >  out/memo.txt
echo "# 2차 기록" >> out/memo.txt
cat out/memo.txt

echo
echo "=== 6) 출력 통로는 둘: 표준 출력(1)과 표준 오류(2) ==="
ls data/delivery.log data/없는파일.log > out/ls_out.txt 2> out/ls_err.txt
echo "[out/ls_out.txt — 정상 출력]";  cat out/ls_out.txt
echo "[out/ls_err.txt — 오류 메시지]"; cat out/ls_err.txt

echo
echo "=== 7) 2>&1 : 오류도 같은 곳으로 합치기 (로그 파일을 남길 때) ==="
ls data/delivery.log data/없는파일.log > out/all.txt 2>&1
cat out/all.txt

echo
echo "=== 8) 2>/dev/null : 오류 메시지만 버리기 ==="
ls data/delivery.log data/없는파일.log 2>/dev/null

echo
echo "=== 9) tee : 화면에도 보여 주고 파일에도 저장 ==="
grep -c "WARN" "$LOG" | tee out/warn_count.txt
echo "파일에 저장된 값: $(cat out/warn_count.txt)"

echo
echo "=== 10) 흔한 실수: 읽는 파일과 쓰는 파일이 같으면 내용이 사라진다 ==="
cp out/memo.txt out/copy.txt
sort out/copy.txt > out/copy.txt       # 셸이 sort 실행 전에 copy.txt 를 먼저 비운다
echo "sort 후 copy.txt 줄 수: $(wc -l < out/copy.txt)  ← 0줄! 결과는 항상 다른 파일에 쓴다"
