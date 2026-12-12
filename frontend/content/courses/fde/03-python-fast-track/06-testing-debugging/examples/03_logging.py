"""예제 3: print 대신 logging — 운영 중인 프로그램이 남기는 기록

같은 배치 작업을 logging 으로 기록하며 레벨, 형식, 모듈별 로거, 예외 기록, 파일 저장을 익힙니다.
"""
import logging
import sys
from pathlib import Path

# ---- 1) 프로그램 시작점에서 '한 번' 설정한다: 레벨, 형식, 어디로
logging.basicConfig(
    level=logging.INFO,                                     # INFO 이상만 기록 (DEBUG 는 버린다)
    format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,                                      # 예제 출력을 보기 쉽게. 기본값은 stderr
)

# ---- 2) 모듈마다 이름 붙은 로거를 만든다 (보통 logging.getLogger(__name__))
log = logging.getLogger("hanbit.delivery")
wms_log = logging.getLogger("hanbit.wms")

LINES = [
    "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 status=FAILED reason=수취거부 ms=388",
    "2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 status=DELIVERED ms=734",
    "2026-04-13 08:31:02 INFO  delivery order=HB-3004 driver=D07 status=DELIVERED ms=abc",
    "2026-04-13 08:50:38 WARN  wms-sync retry attempt=2 host=wms01.hanbit.internal",
]

print("=== 1) 레벨별 기록 ===")
log.debug("이 줄은 보이지 않는다 (DEBUG < INFO)")
log.info("배치 시작: %d줄", len(LINES))                    # %d 자리에 값을 넣는다 (f-string 대신 인자로)
for no, line in enumerate(LINES, start=1):
    kv = dict(p.split("=", 1) for p in line.split() if "=" in p)
    if "order" not in kv:
        wms_log.warning("%d번째 줄: 배송 줄이 아님, 건너뜀 (%s)", no, line[20:45])
        continue
    try:
        ms = int(kv["ms"])
    except ValueError:
        log.exception("%d번째 줄: 처리 시간 해석 실패 order=%s", no, kv["order"])   # 트레이스백까지 기록
        continue
    if kv["status"] == "FAILED":
        log.warning("배송 실패 order=%s driver=%s reason=%s", kv["order"], kv["driver"], kv.get("reason"))
    else:
        log.info("처리 order=%s %dms", kv["order"], ms)
log.info("배치 종료")

# ---- 3) 로거별로 레벨을 다르게: WMS 쪽은 잠시 DEBUG 까지 보고 싶다
print("\n=== 2) 특정 로거만 자세히 ===")
wms_log.setLevel(logging.DEBUG)
logging.getLogger().handlers[0].setLevel(logging.DEBUG)
wms_log.debug("재시도 대기 2초 (이제 보인다)")
log.debug("delivery 로거의 DEBUG 는 여전히 안 보인다")

# ---- 4) 파일에도 남기기: 핸들러 추가
print("\n=== 3) 파일 핸들러 ===")
out = Path("out")
out.mkdir(exist_ok=True)
fh = logging.FileHandler(out / "batch.log", encoding="utf-8")
fh.setLevel(logging.WARNING)                                # 파일에는 WARNING 이상만
fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
logging.getLogger().addHandler(fh)
log.warning("배송 실패 order=HB-3010 driver=D09 reason=부재")
log.info("이 INFO 는 화면에만")
fh.close()
print("out/batch.log 내용:")
print((out / "batch.log").read_text(encoding="utf-8"), end="")

# ---- 5) 하지 말 것: 개인정보와 비밀을 로그에
print("\n=== 4) 로그에 남기면 안 되는 것 ===")
customer = {"order": "HB-3011", "name": "홍길동", "phone": "010-1234-5678", "api_key": "sk-live-abc123"}
log.info("문의 처리 order=%s phone=%s", customer["order"], customer["phone"][:4] + "****")
print("  → 전화번호는 가리고, API 키는 아예 남기지 않는다")
