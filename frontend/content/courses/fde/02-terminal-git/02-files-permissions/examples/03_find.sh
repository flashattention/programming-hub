#!/usr/bin/env bash
# 예제 3: find — 조건으로 파일 찾기
# 한빛물류 WMS 가 매일 떨어뜨리는 내보내기 폴더를 흉내 내어 만들고, 그 안에서 원하는 파일을 찾습니다.

# ---- 연습용 폴더 만들기 ----
mkdir -p wms/export/2026-04-11 wms/export/2026-04-12 wms/logs/archive wms/tmp
echo "order_id,status" > wms/export/2026-04-11/orders.csv
echo "order_id,status" > wms/export/2026-04-12/orders.csv
echo "order_id,driver" > wms/export/2026-04-12/Dispatch.CSV
seq 1 5000 > wms/logs/sync.log                 # 약 24KB 짜리 큰 로그
echo "작은 로그" > wms/logs/app.log
seq 1 3000 > wms/logs/archive/sync-2026-03.log
echo "임시" > wms/tmp/upload.tmp
echo "임시" > wms/export/2026-04-11/part.tmp
touch -d "45 days ago" wms/logs/archive/sync-2026-03.log   # 수정 시각을 45일 전으로
touch -d "3 days ago"  wms/export/2026-04-11/orders.csv

echo "=== 1) find 시작위치: 조건이 없으면 아래의 모든 것을 나열 ==="
find wms | sort

echo
echo "=== 2) -name '패턴': 이름으로 찾기 (패턴은 반드시 따옴표!) ==="
find wms -name '*.csv'

echo
echo "=== 3) -iname: 대소문자 무시 ==="
find wms -iname '*.csv' | sort

echo
echo "=== 4) -type f(파일) / d(디렉터리) ==="
find wms -type d | sort

echo
echo "=== 5) -size +10k: 10KiB 보다 큰 파일 ==="
find wms -type f -size +10k

echo
echo "=== 6) -mtime +30: 마지막 수정이 30일보다 오래된 파일 ==="
find wms -type f -mtime +30

echo
echo "=== 7) -mtime -7: 최근 7일 안에 수정된 CSV (조건을 나열하면 AND) ==="
find wms -type f -name '*.csv' -mtime -7 | sort

echo
echo "=== 8) -maxdepth 2: 두 단계 깊이까지만 ==="
find wms -maxdepth 2 | sort

echo
echo "=== 9) -exec: 찾은 파일마다 명령 실행 ({} 자리에 파일 경로가 들어간다) ==="
find wms -name '*.log' -exec wc -l {} +

echo
echo "=== 10) 지우기 전에는 반드시 먼저 목록을 본다 ==="
echo "지울 대상:"
find wms -name '*.tmp'
find wms -name '*.tmp' -delete
echo "삭제 후 남은 .tmp 개수: $(find wms -name '*.tmp' | wc -l)"

echo
echo "=== 11) du -sh: 폴더가 차지하는 용량 ==="
du -sh wms/logs
