"""예제 3: ProcessPoolExecutor 로 CPU 작업을 병렬 실행합니다.

함수는 모듈 최상위에 두고, 엔트리는 main 가드로 보호합니다.
"""

from concurrent.futures import ProcessPoolExecutor


def sum_squares(limit: int) -> int:
    return sum(i * i for i in range(limit))


def main() -> None:
    limits = [100_000, 200_000, 300_000, 400_000]

    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(sum_squares, limits, chunksize=1))

    print("입력:", limits)
    print("결과:", results)

    assert results == [sum_squares(n) for n in limits]
    assert results == sorted(results)
    print("프로세스 풀 결과가 순차 계산과 일치합니다.")


if __name__ == "__main__":
    main()
