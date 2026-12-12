# hub: expect-fail
"""예제 2: 트레이스백 읽기 — 이 예제는 일부러 실패합니다

야간 배치가 배송 로그를 처리하다 죽었습니다. 출력의 맨 아래부터 위로 읽어 보세요.
  1) 맨 아래 줄: 무슨 예외가, 어떤 메시지로 났는가        → KeyError: 'reason'
  2) 그 바로 위: 어느 파일 몇 번째 줄, 어떤 코드에서 났는가  → describe() 의 rec["reason"]
  3) 더 위로   : 누가 그 함수를 불렀는가 (호출 경로)        → main → process_batch → describe
그리고 '어떤 입력' 때문이었는지는 트레이스백에 없습니다. 그래서 4) 처럼 입력을 함께 남기는 습관이 필요합니다.
"""

LOG = [
    "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부 ms=388",
    "2026-04-13 09:01:09 ERROR delivery order=HB-3007 driver=D11 region=부산 status=FAILED reason=부재 ms=850",
    "2026-04-13 09:12:44 INFO  delivery order=HB-3008 driver=D03 region=서울 status=DELIVERED ms=512",
]


def parse(line: str) -> dict:
    return dict(p.split("=", 1) for p in line.split() if "=" in p)


def describe(rec: dict) -> str:
    return f"{rec['order']} {rec['status']} ({rec['reason']})"     # ← reason 이 없는 줄이 있다


def process_batch(lines: list[str]) -> list[str]:
    out = []
    for no, line in enumerate(lines, start=1):
        print(f"[{no}/{len(lines)}] 처리 중")     # 4) 어디까지 처리했는지 남겨 두면 범인 줄을 좁힐 수 있다
        out.append(describe(parse(line)))
    return out


def main() -> None:
    for summary in process_batch(LOG):
        print(summary)


main()
