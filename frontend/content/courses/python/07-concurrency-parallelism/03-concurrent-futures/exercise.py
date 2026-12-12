"""과제: Future 결과를 순서대로 모으고, 첫 성공을 찾으세요.

구현할 것
1) Outcome
   - frozen dataclass. 필드: index, value=None, error=None
   - ok 프로퍼티: error is None 이면 True
2) run_all(fn, items, workers=4) -> list[Outcome]
   - ThreadPoolExecutor 로 fn(item) 을 제출합니다.
   - 결과는 **입력 순서**대로 Outcome(index=..., value=...) 를 만듭니다.
   - 예외가 난 항목은 Outcome(index=..., error="ValueError: 메시지") 로 담고
     전체를 중단하지 않습니다. (error 문자열은 타입 이름과 메시지를 포함)
   - workers < 1 이면 ValueError
   - 빈 items 는 빈 리스트
3) first_success(fn, items, workers=4) -> Outcome
   - as_completed 로 완료되는 순서대로 보며 첫 성공 Outcome 을 반환합니다.
   - 모두 실패하면 RuntimeError("모든 작업 실패: n건")
   - 빈 items 도 RuntimeError
   - workers < 1 이면 ValueError

실행: python exercise.py
정답: solution.py
"""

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
        # TODO
        return False


def run_all(fn, items, workers: int = 4) -> list[Outcome]:
    # TODO
    return []


def first_success(fn, items, workers: int = 4) -> Outcome:
    # TODO
    raise RuntimeError("아직 구현되지 않았습니다")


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
