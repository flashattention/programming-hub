"""과제: 리스트를 균등한 청크로 나누고 프로세스로 합계를 계산하세요.

구현할 것
1) split_chunks(items, workers) -> list[list[int]]
   - items 를 workers 개 이하의 **연속된** 청크로 나눕니다.
   - 청크 크기는 최대 1만큼 차이 나야 합니다. 앞쪽 청크가 더 큽니다.
   - items 가 비면 [] 를 반환합니다.
   - workers 가 1 미만이면 ValueError
   - workers 가 항목 수보다 크면 항목 수만큼 청크를 만듭니다.
   - 예: [1..10], workers=3 -> [[1,2,3,4], [5,6,7], [8,9,10]]
2) parallel_sum(numbers, workers=2) -> int
   - split_chunks 로 나눈 뒤 ProcessPoolExecutor 로 각 청크 합계를 계산합니다.
   - 빈 입력은 0, workers < 1 이면 ValueError
   - 순차 합계와 결과가 같아야 합니다.

주의
- 프로세스 풀은 함수 안에서만 만들고, 모듈 최상위에서 실행하지 마세요.
- 청크 합계 함수는 모듈 최상위에 두어야 피클할 수 있습니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor


def split_chunks(items: list[int], workers: int) -> list[list[int]]:
    # TODO: 연속된 청크로 나누세요.
    return []


def _sum_chunk(chunk: list[int]) -> int:
    return sum(chunk)


def parallel_sum(numbers: list[int], workers: int = 2) -> int:
    # TODO: 청크로 나눠 프로세스 풀에서 합산하세요.
    return 0


# ---- 자가 채점 ----------------------------------------------------------
if __name__ == "__main__":
    try:
        chunks = split_chunks(list(range(1, 11)), 3)
        assert chunks == [[1, 2, 3, 4], [5, 6, 7], [8, 9, 10]], f"청크가 틀렸습니다: {chunks}"
        assert [len(c) for c in chunks] == [4, 3, 3]
        assert sum(chunks, []) == list(range(1, 11)), "청크를 합치면 원본이어야 합니다"

        small = split_chunks([1, 2], 5)
        assert small == [[1], [2]], "항목 수보다 많은 workers 는 항목 수만큼만 만듭니다"

        assert split_chunks([], 3) == [], "빈 입력은 빈 리스트여야 합니다"

        try:
            split_chunks([1], 0)
        except ValueError:
            pass
        else:
            raise AssertionError("workers < 1 은 ValueError 여야 합니다")

        assert parallel_sum(list(range(20_000)), workers=2) == sum(range(20_000))
        assert parallel_sum([], workers=2) == 0
        assert parallel_sum([7], workers=4) == 7

        try:
            parallel_sum([1, 2], workers=0)
        except ValueError:
            pass
        else:
            raise AssertionError("parallel_sum 의 workers < 1 은 ValueError 여야 합니다")

        data = list(range(1_000))
        result = parallel_sum(data, workers=3)
        assert result == 499_500, f"합계가 틀렸습니다: {result}"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
