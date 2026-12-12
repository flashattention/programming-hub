"""예제 2: Pool 의 map / imap_unordered 와 chunksize"""

import multiprocessing as mp


def score(text: str) -> int:
    return sum(ord(ch) for ch in text)


if __name__ == "__main__":
    texts = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]

    with mp.get_context("spawn").Pool(2) as pool:
        ordered = pool.map(score, texts, chunksize=2)
        streamed = list(pool.imap(score, texts, chunksize=1))
        unordered = list(pool.imap_unordered(score, texts, chunksize=2))

    expected = [score(text) for text in texts]
    print("map:", ordered)
    print("imap:", streamed)
    print("imap_unordered (정렬):", sorted(unordered))

    assert ordered == expected
    assert streamed == expected
    assert sorted(unordered) == sorted(expected)
    print("입력 순서 보존 여부와 무관하게 결과 집합이 일치합니다.")
