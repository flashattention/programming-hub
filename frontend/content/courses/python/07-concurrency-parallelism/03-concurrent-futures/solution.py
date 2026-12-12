"""정답: Future 결과 수집과 첫 성공 찾기"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    index: int
    value: object = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def _check_workers(workers: int) -> None:
    if workers < 1:
        raise ValueError("workers 는 1 이상이어야 합니다")


def run_all(fn, items, workers: int = 4) -> list[Outcome]:
    _check_workers(workers)
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fn, item) for item in items]
        outcomes: list[Outcome] = []
        for index, future in enumerate(futures):
            try:
                outcomes.append(Outcome(index=index, value=future.result()))
            except Exception as exc:
                outcomes.append(Outcome(index=index, error=f"{type(exc).__name__}: {exc}"))
        return outcomes


def first_success(fn, items, workers: int = 4) -> Outcome:
    _check_workers(workers)
    if not items:
        raise RuntimeError("모든 작업 실패: 0건")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, item): index for index, item in enumerate(items)}
        for future in as_completed(futures):
            index = futures[future]
            try:
                return Outcome(index=index, value=future.result())
            except Exception:
                continue
    raise RuntimeError(f"모든 작업 실패: {len(items)}건")


# ---- 자가 채점 ----------------------------------------------------------
if __name__ == "__main__":
    try:
        outcomes = run_all(lambda x: x * x, [1, 2, 3], workers=2)
        assert [o.index for o in outcomes] == [0, 1, 2], "결과는 입력 순서를 유지해야 합니다"
        assert [o.value for o in outcomes] == [1, 4, 9], f"계산 결과가 틀렸습니다: {outcomes}"
        assert all(o.ok for o in outcomes)

        def flaky(x: int) -> int:
            if x % 2:
                raise ValueError(f"홀수:{x}")
            return x

        mixed = run_all(flaky, [0, 1, 2, 3], workers=3)
        assert [o.index for o in mixed] == [0, 1, 2, 3]
        assert mixed[0].ok and mixed[2].ok
        assert not mixed[1].ok and not mixed[3].ok
        assert mixed[1].error is not None and "ValueError" in mixed[1].error
        assert "홀수:1" in mixed[1].error, "예외 메시지가 error 에 담겨야 합니다"
        assert mixed[1].value is None

        assert run_all(flaky, [], workers=2) == [], "빈 입력은 빈 리스트여야 합니다"

        try:
            run_all(flaky, [1], workers=0)
        except ValueError:
            pass
        else:
            raise AssertionError("workers < 1 은 ValueError 여야 합니다")

        def only_two(x: int) -> int:
            if x != 2:
                raise RuntimeError(f"실패:{x}")
            return x * 10

        first = first_success(only_two, [0, 1, 2, 3], workers=3)
        assert first.ok and first.index == 2 and first.value == 20, f"첫 성공이 틀렸습니다: {first}"

        try:
            first_success(lambda x: (_ for _ in ()).throw(ValueError("실패")), [1, 2])
        except RuntimeError as exc:
            assert "모든 작업 실패" in str(exc)
        else:
            raise AssertionError("모두 실패하면 RuntimeError 여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
