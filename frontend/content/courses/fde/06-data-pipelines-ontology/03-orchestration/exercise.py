"""과제: 미니 DAG 실행기를 완성하세요.

- `topo_order(deps)` : 의존성을 만족하는 실행 순서, 사이클이면 ValueError
- `run_dag(tasks, deps, max_retries, base_delay)` : (status, order)
  - 선행 작업이 success 가 아니면 skipped
  - 작업 예외 시 max_retries 까지 재시도
  - 모두 끝나면 status dict 반환

실행: python exercise.py
정답: solution.py
"""

import time
from collections import deque


def topo_order(deps: dict[str, list[str]]) -> list[str]:
    # TODO 1: Kahn 알고리즘으로 위상 정렬, 사이클 검출
    return []


def run_dag(tasks, deps, max_retries: int = 0, base_delay: float = 0.0):
    # TODO 2: topo_order 순서로 실행, 선행 실패 시 skipped, 예외 시 재시도
    return {}, []


if __name__ == "__main__":
    try:
        deps = {"extract": [], "validate": ["extract"], "load": ["validate"], "reconcile": ["load"], "notify": ["reconcile"]}
        calls: dict[str, int] = {}

        def make(name):
            def task():
                calls[name] = calls.get(name, 0) + 1

            return task

        status, order = run_dag({n: make(n) for n in deps}, deps)
        assert order == ["extract", "validate", "load", "reconcile", "notify"], order
        assert all(v == "success" for v in status.values()), status
        assert all(calls[n] == 1 for n in deps), calls

        def failing():
            raise RuntimeError("boom")

        status, order = run_dag({**{n: make(n) for n in deps}, "validate": failing}, deps)
        assert status["validate"] == "failed", status
        assert status["load"] == "skipped" and status["reconcile"] == "skipped", status
        assert status["extract"] == "success", status

        attempts = {"n": 0}

        def flaky():
            attempts["n"] += 1
            if attempts["n"] < 3:
                raise RuntimeError("temporary")

        status, _ = run_dag({"extract": flaky}, {"extract": []}, max_retries=2, base_delay=0)
        assert status["extract"] == "success", status
        assert attempts["n"] == 3, attempts

        try:
            topo_order({"a": ["b"], "b": ["a"]})
        except ValueError:
            pass
        else:
            raise AssertionError("사이클이 있으면 ValueError 를 내야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
