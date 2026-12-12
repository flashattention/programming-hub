"""정답: 버그 리포트를 받아 고치고, 다시는 같은 버그가 나지 않게 테스트로 잠그기

운영팀에서 버그 리포트가 왔습니다.

    [버그] 4/13 야간 배송 로그 집계 배치 중단
    - 증상: 02:10 배치가 KeyError: 'reason' 으로 중단, 그날 집계 리포트 미발송
    - 재현: parse_line("2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 region=경기 status=DELIVERED ms=734")
    - 기대: reason 이 없는 줄은 reason=None 으로 처리되어야 함
    - 환경: 운영 서버 배치, hanbit_tools 0.1.0

TODO 1  parse_line 의 버그를 고치세요. 계약(아래 docstring)을 모두 지켜야 합니다.

TODO 2  아래 '테스트' 구역에 pytest 테스트 함수를 더 쓰세요(test_ 로 시작, 예시 포함 4개 이상).
        채점은 여러분의 테스트를 '일부러 망가뜨린 parse_line 4가지' 에 대해 실행해 봅니다.
        망가진 버전마다 여러분의 테스트 중 하나 이상이 실패해야(= 버그를 잡아야) 합니다.
        어떤 망가짐인지는 공개하지 않습니다. 계약의 각 항목을 하나씩 검사하는 테스트를 쓰면 됩니다.
        (힌트: reason 이 없는 줄, ms 의 타입, 배송 줄이 아닌 줄의 예외(pytest.raises), status 값)

TODO 3  summarize 의 print 를 logging 으로 바꾸세요.
        - 해석할 수 없는 줄마다 log.warning 으로 "N번째 줄" 이 들어간 메시지를 남깁니다 (N 은 1부터)
        - 마지막에 log.info 로 요약을 남깁니다
        - 표준 출력(print)에는 아무것도 쓰지 않습니다
        - 반환값(상태별 건수 dict)은 그대로입니다
"""
import logging

import pytest

log = logging.getLogger("hanbit.delivery")


def parse_line(line: str) -> dict:
    """배송 로그 한 줄을 dict 로 해석한다.

    계약
    - 반환 키: ts, level, order, driver, status, reason, ms
    - ts 는 "2026-04-13T08:20:13" 처럼 날짜와 시각을 T 로 잇는다
    - reason 이 없는 줄은 reason=None
    - ms 는 int
    - status 는 로그에 적힌 그대로(대문자)
    - 배송 줄(" delivery " 가 있는 줄)이 아니거나 order/driver/status/ms 중 하나라도 없으면 ValueError
    """
    parts = line.split()
    if len(parts) < 4 or parts[3] != "delivery":
        raise ValueError(f"배송 줄이 아님: {line[:40]!r}")
    kv = dict(p.split("=", 1) for p in parts[4:] if "=" in p)
    if not {"order", "driver", "status", "ms"} <= kv.keys():
        raise ValueError(f"필수 필드 누락: {line[:40]!r}")
    return {
        "ts": f"{parts[0]}T{parts[1]}",
        "level": parts[2],
        "order": kv["order"],
        "driver": kv["driver"],
        "status": kv["status"],
        "reason": kv.get("reason"),
        "ms": int(kv["ms"]),
    }


def summarize(lines: list[str]) -> dict[str, int]:
    """상태별 건수를 센다. 해석할 수 없는 줄은 건너뛴다."""
    counts: dict[str, int] = {}
    skipped = 0
    for no, line in enumerate(lines, start=1):
        try:
            rec = parse_line(line)
        except ValueError as e:
            skipped += 1
            log.warning("%d번째 줄 건너뜀: %s", no, e)
            continue
        counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    log.info("요약: %s, 건너뜀 %d줄", counts, skipped)
    return counts


# ---- 테스트 (TODO 2: 여기에 테스트를 더 쓰세요)
FAILED_LINE = "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부 ms=388"


def test_parse_failed_line():
    rec = parse_line(FAILED_LINE)
    assert rec["order"] == "HB-3002"
    assert rec["driver"] == "D11"
    assert rec["reason"] == "수취거부"


def test_reason_is_none_when_missing():
    # 버그 리포트의 재현 입력을 그대로 테스트로 — 같은 버그가 다시 들어오면 이 테스트가 잡는다
    rec = parse_line("2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 region=경기 status=DELIVERED ms=734")
    assert rec["reason"] is None
    assert rec["status"] == "DELIVERED"


def test_ms_is_int_and_ts_joined():
    rec = parse_line(FAILED_LINE)
    assert rec["ms"] == 388 and isinstance(rec["ms"], int)
    assert rec["ts"] == "2026-04-13T08:20:13"


@pytest.mark.parametrize("line", [
    "2026-04-13 08:50:38 WARN  wms-sync retry attempt=2 host=wms01.hanbit.internal",
    "2026-04-13 09:00:00 INFO  delivery order=HB-3001 ms=12",
    "",
])
def test_rejects_non_delivery_or_incomplete(line):
    with pytest.raises(ValueError):
        parse_line(line)


def test_status_kept_as_is():
    assert parse_line(FAILED_LINE)["status"] == "FAILED"


# ---- 자가 채점 (고치지 마세요)
def _grade() -> None:
    import contextlib
    import io
    ok_line = "2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 region=경기 status=DELIVERED ms=734"
    try:
        rec = parse_line(ok_line)
    except KeyError as e:
        raise AssertionError(f"TODO 1: 버그 리포트의 재현 입력에서 아직 KeyError {e} 가 납니다") from None
    assert rec == {"ts": "2026-04-13T08:26:29", "level": "INFO", "order": "HB-3003", "driver": "D07",
                   "status": "DELIVERED", "reason": None, "ms": 734}, f"TODO 1: 계약과 다른 결과 — {rec}"
    assert parse_line(FAILED_LINE)["reason"] == "수취거부", "TODO 1: reason 이 있는 줄은 그 값을 그대로 돌려줘야 합니다"
    for bad in ["2026-04-13 08:50:38 WARN  wms-sync retry attempt=2", "2026-04-13 09:00:00 INFO  delivery order=HB-3001 ms=1", "", "잘못된 줄"]:
        with pytest.raises(ValueError):
            parse_line(bad)

    correct = parse_line

    def m_reason(line):                 # 버그 리포트의 그 버그
        r = correct(line)
        if r["reason"] is None:
            raise KeyError("reason")
        return r

    def m_ms(line):
        r = correct(line)
        return {**r, "ms": str(r["ms"])}

    def m_no_raise(line):
        try:
            return correct(line)
        except ValueError:
            return {}

    def m_status(line):
        r = correct(line)
        return {**r, "status": r["status"].lower()}

    class Swap:
        """pytest 가 이 파일을 모듈로 불러와 테스트할 때, 테스트마다 parse_line 을 impl 로 바꿔 끼운다."""

        def __init__(self, impl):
            self.impl, self.collected = impl, 0

        def pytest_collection_modifyitems(self, items):
            self.collected = len(items)

        @pytest.hookimpl(tryfirst=True)
        def pytest_runtest_call(self, item):
            item.module.parse_line = self.impl

    def run_pytest(impl, quiet=True) -> tuple[int, int]:
        swap = Swap(impl)
        args = [__file__, "-p", "no:cacheprovider"] + (["-qq", "--tb=no", "--no-header"] if quiet else ["-q"])
        if quiet:
            with contextlib.redirect_stdout(io.StringIO()):
                code = pytest.main(args, plugins=[swap])
        else:
            code = pytest.main(args, plugins=[swap])
        return int(code), swap.collected

    code, collected = run_pytest(correct)
    assert collected >= 4, f"TODO 2: 테스트가 {collected}개입니다. test_ 로 시작하는 테스트를 4개 이상 쓰세요"
    assert code == 0, "TODO 2: 올바른 parse_line 에서도 실패하는 테스트가 있습니다. 테스트의 기대값을 계약과 비교해 보세요"
    for label, mutant in [("망가짐 A", m_reason), ("망가짐 B", m_ms), ("망가짐 C", m_no_raise), ("망가짐 D", m_status)]:
        code, _ = run_pytest(mutant)
        assert code == 1, (
            f"TODO 2: 여러분의 테스트가 {label} 를 잡지 못했습니다. 계약 항목(reason=None, ms 타입, ValueError, status)을 하나씩 검사하세요"
        )

    lines = [FAILED_LINE, ok_line, "2026-04-13 08:50:38 WARN  wms-sync retry attempt=2", ok_line, "깨진 줄"]
    records: list[logging.LogRecord] = []

    class Grab(logging.Handler):
        def emit(self, record):
            records.append(record)

    h = Grab(level=logging.DEBUG)
    log.addHandler(h)
    old_level = log.level
    log.setLevel(logging.DEBUG)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            result = summarize(lines)
    finally:
        log.removeHandler(h)
        log.setLevel(old_level)
    assert result == {"FAILED": 1, "DELIVERED": 2}, f"TODO 3: 반환값은 그대로여야 합니다 — {result}"
    assert buf.getvalue() == "", "TODO 3: summarize 는 print 로 아무것도 출력하지 않아야 합니다 (logging 으로 바꾸세요)"
    warns = [r.getMessage() for r in records if r.levelno == logging.WARNING]
    assert len(warns) == 2, f"TODO 3: 건너뛴 2줄마다 log.warning 이 하나씩 있어야 합니다 (지금 {len(warns)}개)"
    assert "3번째 줄" in warns[0] and "5번째 줄" in warns[1], f"TODO 3: 경고 메시지에 'N번째 줄' 이 들어가야 합니다 — {warns}"
    assert any(r.levelno == logging.INFO for r in records), "TODO 3: 마지막 요약은 log.info 로 남기세요"

    print("올바른 parse_line 으로 여러분의 테스트를 실행한 결과:")
    run_pytest(correct, quiet=False)
    print("✅ 모든 테스트 통과!")


if __name__ == "__main__":
    _grade()
