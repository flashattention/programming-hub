"""정답: 균등 청크 분할과 프로세스 기반 합계"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor


def split_chunks(items: list[int], workers: int) -> list[list[int]]:
    if workers < 1:
        raise ValueError("workers 는 1 이상이어야 합니다")
    if not items:
        return []

    count = min(workers, len(items))
    size, remainder = divmod(len(items), count)
    chunks: list[list[int]] = []
    start = 0
    for index in range(count):
        end = start + size + (1 if index < remainder else 0)
        chunks.append(items[start:end])
        start = end
    return chunks


def _sum_chunk(chunk: list[int]) -> int:
    return sum(chunk)


def parallel_sum(numbers: list[int], workers: int = 2) -> int:
    chunks = split_chunks(numbers, workers)
    if not chunks:
        return 0
    with ProcessPoolExecutor(max_workers=min(workers, len(chunks))) as pool:
        return sum(pool.map(_sum_chunk, chunks))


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
