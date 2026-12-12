"""과제: InterpreterPoolExecutor로 격리 실행하고 빌드 상태를 보고하세요.

구현할 것
1) run_isolated(fn, items, workers=2) -> list
   - concurrent.futures.InterpreterPoolExecutor 로 fn(item) 을 실행합니다.
   - 결과는 입력 순서를 유지합니다.
   - workers < 1 이면 ValueError, 빈 items 는 빈 리스트
   - 작업 예외는 그대로 전파합니다.
2) interpreter_ids(items, workers=2) -> list[int]
   - 각 작업이 실행된 서브인터프리터의 id 를 반환합니다.
   - 메인 인터프리터 id(0)와 다른 값이어야 합니다.
3) gil_state() -> bool
   - sys._is_gil_enabled() 가 있으면 그 값을, 없으면 True 를 반환합니다.
4) build_kind() -> str
   - gil_state() 가 True 이면 "gil", False 이면 "free-threaded"

실행: python exercise.py
정답: solution.py
"""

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
    # TODO
    return []


def interpreter_ids(items, workers: int = 2) -> list[int]:
    # TODO
    return []


def gil_state() -> bool:
    # TODO
    return False


def build_kind() -> str:
    # TODO
    return "unknown"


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
