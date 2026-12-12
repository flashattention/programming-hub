"""실습: MaxSim 페이지 점수·마크다운 표 파싱·페이지 선택

1. maxsim(query_vecs, page_vecs) -> float
   query_vecs: (n_q, d), page_vecs: (n_p, d) 인 numpy 배열.
   각 질의 벡터에 대해 페이지 벡터와의 내적 최댓값을 구하고, 그 값들을 모두 더해
   float 로 돌려준다. 입력이 비어 있으면 0.0.

2. parse_markdown_table(markdown) -> tuple[list[str], list[list[str]]]
   파이프로 구분된 마크다운 표를 파싱한다.
   첫 줄은 헤더, 둘째 줄은 구분선(---)이므로 건너뛴다.
   이후 줄은 셀 앞뒤 공백을 제거해 행으로 만든다.
   헤더와 셀 수가 다른 행은 버린다.
   빈 줄은 무시한다.

3. select_pages(scores, k=2, min_score=0.0) -> list[tuple[str, float]]
   scores 는 {페이지 ID: 점수} 다. 점수 내림차순, 동점이면 ID 오름차순으로 정렬해
   상위 k개를 돌려준다. 점수가 min_score 미만인 페이지는 제외한다.
"""

import numpy as np


def maxsim(query_vecs: np.ndarray, page_vecs: np.ndarray) -> float:
    if len(query_vecs) == 0 or len(page_vecs) == 0:
        return 0.0
    sims = np.asarray(query_vecs) @ np.asarray(page_vecs).T
    return float(sims.max(axis=1).sum())


def parse_markdown_table(markdown: str) -> tuple[list[str], list[list[str]]]:
    lines = [line.strip() for line in markdown.strip().splitlines() if line.strip()]
    if not lines:
        return [], []
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    header = rows[0]
    body = [row for row in rows[2:] if len(row) == len(header)]
    return header, body


def select_pages(scores: dict[str, float], k: int = 2, min_score: float = 0.0) -> list[tuple[str, float]]:
    items = [(page, score) for page, score in scores.items() if score >= min_score]
    items.sort(key=lambda pair: (-pair[1], pair[0]))
    return items[:k]


if __name__ == "__main__":
    q = np.array([[1.0, 0.0], [0.0, 1.0]])
    p = np.array([[1.0, 0.0], [0.0, 1.0]])
    print(maxsim(q, p))
    print(parse_markdown_table("| a | b |\n|---|---|\n| 1 | 2 |"))
    print(select_pages({"p1": 1.2, "p2": 0.9, "p3": 1.2}))

    # ------------------------------------------------------------------ 자가 채점
    q = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    page = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    assert abs(maxsim(q, page) - 2.0) < 1e-9, "두 질의 토큰이 모두 완벽히 맞으면 2"
    page2 = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    assert abs(maxsim(q, page2) - 1.0) < 1e-9, "두 번째 토큰이 맞지 않으면 1"
    assert maxsim(np.zeros((0, 3)), page) == 0.0, "빈 질의는 0"
    assert maxsim(q, np.zeros((0, 3))) == 0.0, "빈 페이지는 0"

    table = """| 연차 | 월 요금 | 계약 기간 |
    |---|---|---|
    | 1년차 | 90,000 | 12개월 |
    | 3년차 | 120,000 | 24개월 |
    | 잘못된 행 | 1 |"""
    header, rows = parse_markdown_table(table)
    assert header == ["연차", "월 요금", "계약 기간"], f"헤더: {header}"
    assert rows == [["1년차", "90,000", "12개월"], ["3년차", "120,000", "24개월"]], f"행: {rows}"
    assert parse_markdown_table("") == ([], []), "빈 표"
    assert parse_markdown_table("| a |\n|---|\n| 1 |") == (["a"], [["1"]]), "한 열 표"

    scores = {"p1": 1.2, "p2": 0.9, "p3": 1.2, "p4": -0.1}
    assert select_pages(scores) == [("p1", 1.2), ("p3", 1.2)], f"동점은 ID 순: {select_pages(scores)}"
    assert select_pages(scores, k=1) == [("p1", 1.2)], "k 제한"
    assert select_pages(scores, min_score=1.0) == [("p1", 1.2), ("p3", 1.2)], "임계값"
    assert select_pages(scores, k=0) == [], "k=0"
    assert select_pages({}, k=2) == [], "빈 점수"

    print("✅ 모든 테스트 통과!")
