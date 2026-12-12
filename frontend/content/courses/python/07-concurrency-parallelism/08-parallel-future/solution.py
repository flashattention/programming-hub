"""정답: 서브인터프리터 풀과 빌드 상태 보고"""

from __future__ import annotations

import sys
from concurrent.futures import InterpreterPoolExecutor

import concurrent.interpreters as interpreters

STATE: list[int] = []


def square(value: int) -> int:
    return value * value


def append_state(value: int) -> int:
    STATE.append(value)
    return len(STATE)


def worker_id(_: int) -> int:
    return interpreters.get_current().id


def boom(value: int) -> int:
    raise ValueError(f"실패:{value}")


def run_isolated(fn, items, workers: int = 2) -> list:
    if workers < 1:
        raise ValueError("workers 는 1 이상이어야 합니다")
    if not items:
        return []
    with InterpreterPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def interpreter_ids(items, workers: int = 2) -> list[int]:
    return run_isolated(worker_id, list(items), workers=workers)


def gil_state() -> bool:
    if hasattr(sys, "_is_gil_enabled"):
        return bool(sys._is_gil_enabled())
    return True


def build_kind() -> str:
    return "gil" if gil_state() else "free-threaded"


# ---- 자가 채점 ----------------------------------------------------------
if __name__ == "__main__":
    try:
        squares = run_isolated(square, [1, 2, 3, 4], workers=2)
        assert squares == [1, 4, 9, 16], f"결과 순서가 틀렸습니다: {squares}"
        assert run_isolated(square, [], workers=2) == []

        try:
            run_isolated(square, [1], workers=0)
        except ValueError:
            pass
        else:
            raise AssertionError("workers < 1 은 ValueError 여야 합니다")

        try:
            run_isolated(boom, [1])
        except ValueError as exc:
            assert "실패:1" in str(exc)
        else:
            raise AssertionError("서브인터프리터의 예외가 전파되어야 합니다")

        ids = interpreter_ids(list(range(4)), workers=2)
        assert len(ids) == 4, f"id 를 4개 반환해야 합니다: {ids}"
        assert all(isinstance(i, int) and i >= 1 for i in ids), f"서브인터프리터 id 가 이상합니다: {ids}"
        assert interpreters.get_current().id == 0
        assert all(i != 0 for i in ids), "메인 인터프리터 id 가 섞이면 안 됩니다"

        state_result = run_isolated(append_state, [10, 20], workers=1)
        assert state_result == [1, 2], state_result
        assert STATE == [], "메인 모듈의 전역 상태는 서브인터프리터와 공유되지 않습니다"

        expected_gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
        assert gil_state() is expected_gil
        assert build_kind() == ("gil" if expected_gil else "free-threaded")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
