"""실습: 구조 기반 청킹 + 의미적 청킹 직접 만들기

1. split_markdown(md, max_level=3)
   마크다운을 제목 단위의 '절' 로 나눕니다. 결과는 [{"path": [제목들], "text": 본문}, ...] 입니다.
   - 제목 줄: '#' 1~6개 + 공백 + 제목. 수준(# 개수)이 max_level 이하인 제목만 절을 나눕니다
     (더 깊은 제목 줄은 본문으로 둡니다)
   - path 는 '제목 경로' 입니다. 수준 L 의 제목을 만나면, 경로에서 수준이 L 이상인 제목을 모두 걷어 내고 새 제목을 붙입니다
     예: ["정책", "4. 환불"] 에서 '### 카드' → ["정책", "4. 환불", "카드"], 이어서 '## 5. 교환' → ["정책", "5. 교환"]
     (그래서 제목마다 수준을 함께 기억해 두어야 합니다. 예: [(1, "정책"), (2, "4. 환불")])
   - 코드 블록(``` 로 시작하는 줄 사이) 안의 줄은 '#' 으로 시작해도 제목이 아닙니다
   - text 는 그 절의 본문 줄들을 "\n" 으로 이어 앞뒤 공백을 strip 한 것. 본문이 비어 있는 절은 결과에 넣지 않습니다
   - 첫 제목보다 앞에 있는 본문은 path=[] 인 절이 됩니다

2. window_similarities(sents, encode, window)
   경계 i(문장 i 와 문장 i+1 사이)마다 '왼쪽 window 문장' 과 '오른쪽 window 문장' 의 유사도를 잽니다.
   - 왼쪽 = sents[i-window+1 .. i] 를 " " 로 이은 글, 오른쪽 = sents[i+1 .. i+window] 를 " " 로 이은 글
   - 양쪽에 window 문장을 다 채울 수 있는 경계만 계산합니다 (i = window-1 부터 len(sents)-window-1 까지)
   - encode(글 리스트) 는 정규화된 벡터 배열 (n, d) 를 돌려줍니다. 유사도 = 내적
   - 반환: {경계 i: 유사도(float)}

3. semantic_chunks(sents, encode, window, n_chunks)
   유사도가 가장 낮은 (n_chunks - 1) 개의 경계에서 잘라, 문장들을 " " 로 이은 청크 리스트를 돌려줍니다.
   경계 i 에서 자른다 = 문장 i 까지가 한 청크, 문장 i+1 부터 다음 청크.
"""

import re
from pathlib import Path

import numpy as np

HEADER = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


# 1. 제목 기반 분할
def split_markdown(md: str, max_level: int = 3) -> list[dict]:
    sections: list[dict] = []
    path: list[str] = []
    body: list[str] = []
    in_code = False

    def flush() -> None:
        text = "\n".join(body).strip()
        if text:
            sections.append({"path": [title for _, title in path], "text": text})
        body.clear()

    for line in md.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            body.append(line)
            continue
        m = None if in_code else HEADER.match(line)
        if m and len(m.group(1)) <= max_level:
            flush()
            level = len(m.group(1))
            while path and path[-1][0] >= level:
                path.pop()
            path.append((level, m.group(2)))
        else:
            body.append(line)
    flush()
    return sections


# 2. 창(window) 유사도
def window_similarities(sents: list[str], encode, window: int) -> dict[int, float]:
    gaps = list(range(window - 1, len(sents) - window))
    if not gaps:
        return {}
    left = encode([" ".join(sents[i - window + 1 : i + 1]) for i in gaps])
    right = encode([" ".join(sents[i + 1 : i + 1 + window]) for i in gaps])
    return {i: float(s) for i, s in zip(gaps, np.sum(left * right, axis=1))}


# 3. 의미적 청킹
def semantic_chunks(sents: list[str], encode, window: int, n_chunks: int) -> list[str]:
    sims = window_similarities(sents, encode, window)
    cut = set(sorted(sims, key=sims.get)[: n_chunks - 1])
    chunks, cur = [], []
    for i, s in enumerate(sents):
        cur.append(s)
        if i in cut:
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


if __name__ == "__main__":
    for s in split_markdown(Path("data/policy.md").read_text(encoding="utf-8")):
        print(" > ".join(s["path"]), f"({len(s['text'])}자)")

    # ------------------------------------------------------------------ 자가 채점
    # 1) 제목 기반 분할
    md = "# 정책\n\n개요 문장.\n\n## 1. 반품\n\n7일 이내.\n\n## 2. 환불\n\n### 카드\n\n3~7일.\n\n### 계좌\n\n등록 계좌로.\n\n## 3. 교환\n\n14일 이내.\n"
    got = split_markdown(md)
    want = [
        {"path": ["정책"], "text": "개요 문장."},
        {"path": ["정책", "1. 반품"], "text": "7일 이내."},
        {"path": ["정책", "2. 환불", "카드"], "text": "3~7일."},
        {"path": ["정책", "2. 환불", "계좌"], "text": "등록 계좌로."},
        {"path": ["정책", "3. 교환"], "text": "14일 이내."},
    ]
    assert got == want, f"제목 경로와 본문이 기대와 다릅니다.\n 기대: {want}\n 결과: {got}"

    assert split_markdown("머리말.\n# 제목\n본문") == [{"path": [], "text": "머리말."}, {"path": ["제목"], "text": "본문"}], (
        "첫 제목 앞의 본문은 path=[] 인 절입니다"
    )
    code = "## 설치\n\n아래를 실행합니다.\n\n```bash\n# 이것은 주석\npip install x\n```\n\n## 사용\n\n끝."
    got = split_markdown(code)
    assert [s["path"] for s in got] == [["설치"], ["사용"]], f"코드 블록 안의 '# 주석' 은 제목이 아닙니다: {[s['path'] for s in got]}"
    assert "# 이것은 주석" in got[0]["text"] and "```" in got[0]["text"], "코드 블록은 본문에 그대로 남아야 합니다"
    deep = "# A\n## B\n#### 깊은 제목\n내용"
    assert split_markdown(deep) == [{"path": ["A", "B"], "text": "#### 깊은 제목\n내용"}], "max_level 보다 깊은 제목은 본문으로 둡니다"
    assert split_markdown(deep, max_level=4) == [{"path": ["A", "B", "깊은 제목"], "text": "내용"}], "max_level 인자를 사용하세요"
    assert split_markdown("# A\n## B\n### C\n## D\n본문") == [{"path": ["A", "D"], "text": "본문"}], (
        "더 얕은 제목을 만나면 path 의 깊은 부분을 버려야 합니다"
    )

    policy = split_markdown(Path("data/policy.md").read_text(encoding="utf-8"))
    assert len(policy) == 8, f"data/policy.md 는 본문이 있는 절 8개로 나뉘어야 합니다: {len(policy)}개"
    card = next(s for s in policy if s["path"][-1] == "결제 수단별 환불")
    assert card["path"] == ["한빛마켓 교환·반품 정책", "4. 환불 절차와 기간", "결제 수단별 환불"], card["path"]
    assert all(not s["text"].startswith("#") for s in policy), "제목 줄은 본문에 들어가면 안 됩니다"

    # 2) 창 유사도 — 가짜 encode: 글에 들어 있는 '가/나/다' 의 개수로 만든 벡터
    def fake_encode(texts: list[str]) -> np.ndarray:
        v = np.array([[t.count("가"), t.count("나"), t.count("다")] for t in texts], dtype=float) + 0.01
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    calls: list[list[str]] = []

    def spy(texts):
        calls.append(list(texts))
        return fake_encode(texts)

    toy = ["가가", "가가", "가나", "나나", "나나", "다다"]
    sims = window_similarities(toy, spy, 1)
    assert sorted(sims) == [0, 1, 2, 3, 4], f"window=1 이면 모든 경계(0~4)를 계산합니다: {sorted(sims)}"
    assert all(isinstance(v, float) for v in sims.values()), "유사도는 float 로 돌려주세요"
    sims2 = window_similarities(toy, fake_encode, 2)
    assert sorted(sims2) == [1, 2, 3], f"window=2 이면 양쪽에 2문장을 채울 수 있는 경계 1~3 만 계산합니다: {sorted(sims2)}"
    calls.clear()
    window_similarities(toy, spy, 2)
    flat = [t for c in calls for t in c]
    assert "가가 가나" in flat and "나나 나나" in flat, f"경계 2 의 왼쪽은 '가가 가나', 오른쪽은 '나나 나나' 입니다. encode 에 들어간 글: {flat}"
    assert abs(sims2[2] - float(fake_encode(["가가 가나"])[0] @ fake_encode(["나나 나나"])[0])) < 1e-6, "유사도는 두 벡터의 내적입니다"
    assert len(calls) <= 2, f"encode 는 글 리스트를 한 번에 받습니다. 경계마다 따로 부르지 말고 왼쪽·오른쪽을 묶어 호출하세요 ({len(calls)}번 호출)"

    # 3) 의미적 청킹
    toy2 = ["가가", "가가", "가가", "나나", "나나", "다다", "다다", "다다"]
    assert semantic_chunks(toy2, fake_encode, 1, 3) == ["가가 가가 가가", "나나 나나", "다다 다다 다다"], semantic_chunks(toy2, fake_encode, 1, 3)
    assert semantic_chunks(toy2, fake_encode, 1, 1) == [" ".join(toy2)], "n_chunks=1 이면 자르지 않습니다"
    assert semantic_chunks(toy2, fake_encode, 2, 2) in (["가가 가가 가가", "나나 나나 다다 다다 다다"], ["가가 가가 가가 나나 나나", "다다 다다 다다"]), (
        "가장 유사도가 낮은 경계 한 곳에서 잘라야 합니다"
    )

    from hublab import embed

    meeting = Path("data/meeting.txt").read_text(encoding="utf-8").strip()
    sents = [s for s in re.split(r"(?<=[.?!])\s+", meeting) if s]
    chunks = semantic_chunks(sents, embed.encode, 2, 3)
    assert len(chunks) == 3 and " ".join(chunks) == " ".join(sents), "청크를 이으면 원래 문장 순서 그대로여야 합니다"
    starts = [c[:12] for c in chunks]
    assert starts == ["이번 주 수도권 물류센", "12월 적립금 이벤트는", "지난 화요일 저녁 앱 "], f"회의록을 세 안건(배송 지연·적립금·결제 오류)으로 나눠야 합니다: {starts}"

    print("✅ 모든 테스트 통과!")
