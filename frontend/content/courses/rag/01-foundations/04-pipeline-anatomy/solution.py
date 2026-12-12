"""실습: 실패 단계 진단기 — 틀린 답이 어느 단계의 책임인지 가려내기

RAG 파이프라인이 남긴 실행 기록(case)을 보고 실패 단계를 분류하는 도구를 만듭니다.
기록 하나는 다음 모양의 dict 입니다.

    {
      "question":  질문,
      "fact":      답에 꼭 들어가야 할 사실 (예: "7일 이내"),
      "documents": 지식 베이스의 원본 문서들 (list[str]),
      "chunks":    색인된 청크들 (list[str]),
      "retrieved": 검색된 청크의 번호들, 순위 순서 (list[int]),
      "answer":    모델이 쓴 답,
    }

사실이 어떤 글에 들어 있는지는 이미 있는 has(text, fact) 로 판단합니다(공백·줄바꿈 차이는 무시).

1. diagnose(case) → "missing_content" | "chunking" | "retrieval" | "generation" | "ok"
   위쪽 단계부터 차례로 따집니다. 먼저 걸리는 것이 답입니다.
   - 어느 문서에도 사실이 없다                 → "missing_content"
   - 문서에는 있는데 어느 청크에도 없다        → "chunking"
   - 청크에는 있는데 검색된 청크에는 없다      → "retrieval"
   - 검색된 청크에 있는데 답에는 없다          → "generation"
   - 답에 있다                                 → "ok"
2. stage_counts(cases) → 다섯 단계 이름을 모두 키로 갖는 dict (해당 건수가 없으면 0)
3. retrieval_hit_rate(cases) → 검색 단계만의 성적 (0.0 ~ 1.0)
   - 분모: 사실이 청크 어딘가에 들어 있는 기록 수 (검색이 찾을 수 '있었던' 질문)
   - 분자: 그중 검색된 청크에 사실이 들어 있는 기록 수
   - 분모가 0 이면 0.0
4. bottleneck(cases) → 실패가 가장 많은 단계 이름 ("ok" 는 제외)
   - 건수가 같으면 더 위쪽 단계(STAGES 에서 앞에 있는 것)를 고릅니다
   - 실패가 하나도 없으면 "ok"
"""

STAGES = ["missing_content", "chunking", "retrieval", "generation", "ok"]


def has(text: str, fact: str) -> bool:
    """fact 가 text 안에 들어 있는가. 공백·줄바꿈 차이는 무시한다."""
    return "".join(fact.split()) in "".join(text.split())


# 1. 한 건 진단
def diagnose(case: dict) -> str:
    fact = case["fact"]
    if not any(has(d, fact) for d in case["documents"]):
        return "missing_content"
    if not any(has(c, fact) for c in case["chunks"]):
        return "chunking"
    if not any(has(case["chunks"][i], fact) for i in case["retrieved"]):
        return "retrieval"
    if not has(case["answer"], fact):
        return "generation"
    return "ok"


# 2. 단계별 건수
def stage_counts(cases: list[dict]) -> dict[str, int]:
    counts = {s: 0 for s in STAGES}
    for case in cases:
        counts[diagnose(case)] += 1
    return counts


# 3. 검색 단계만의 성적
def retrieval_hit_rate(cases: list[dict]) -> float:
    findable = [c for c in cases if any(has(ch, c["fact"]) for ch in c["chunks"])]
    if not findable:
        return 0.0
    hits = sum(any(has(c["chunks"][i], c["fact"]) for i in c["retrieved"]) for c in findable)
    return hits / len(findable)


# 4. 가장 먼저 고칠 곳
def bottleneck(cases: list[dict]) -> str:
    counts = stage_counts(cases)
    failures = [s for s in STAGES if s != "ok" and counts[s] > 0]
    if not failures:
        return "ok"
    return max(failures, key=lambda s: counts[s])  # max 는 값이 같으면 앞에 있는 것을 고른다


# ---------------------------------------------------------------- 실행 기록 (고객센터 봇의 하루치 로그에서 뽑았다고 생각하세요)
DOCS = [
    "반품 규정\n상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 단순 변심으로 반품하면 왕복 배송비 6,000원을 고객이 부담합니다.",
    "배송 안내\n기본 배송비는 3,000원입니다. 50,000원 이상 주문하면 배송비가 무료입니다.",
    "적립금 안내\n구매 금액의 1%가 적립금으로 쌓입니다. 적립금은 쌓인 날부터 1년이 지나면 사라집니다.",
]
CHUNKS = [
    "반품 규정\n상품을 받은 날부터 7일 이내에 반품을 신청할 수 있습니다. 단순 변심으로 반품하면 왕복 배송비 6,000",  # 뒤가 잘렸다
    "원을 고객이 부담합니다.",
    "배송 안내\n기본 배송비는 3,000원입니다. 50,000원 이상 주문하면 배송비가 무료입니다.",
    "적립금 안내\n구매 금액의 1%가 적립금으로 쌓입니다. 적립금은 쌓인 날부터 1년이 지나면 사라집니다.",
]


def case(question: str, fact: str, retrieved: list[int], answer: str) -> dict:
    return {"question": question, "fact": fact, "documents": DOCS, "chunks": CHUNKS, "retrieved": retrieved, "answer": answer}


LOG = [
    case("반품은 며칠 안에 해야 하나요?", "7일 이내", [0, 1], "받은 날부터 7일 이내에 신청하시면 됩니다. [1]"),
    case("반품 배송비는 얼마인가요?", "6,000원", [0, 1], "왕복 배송비는 고객 부담입니다."),
    case("무료 배송 기준이 뭐예요?", "50,000원 이상", [3, 0], "자료에서 찾을 수 없습니다."),
    case("포인트 유효기간이 있나요?", "1년이 지나면", [2, 0], "자료에서 찾을 수 없습니다."),
    case("적립은 몇 퍼센트인가요?", "1%", [3, 2], "적립금은 구매 금액에 따라 쌓입니다."),
    case("선물 포장은 얼마인가요?", "2,000원", [2, 3], "기본 배송비는 3,000원입니다."),
    case("적립금은 언제 사라지나요?", "1년이 지나면", [3], "쌓인 날부터 1년이\n지나면 사라집니다. [1]"),
]

if __name__ == "__main__":
    for c in LOG:
        print(f"{diagnose(c):<16} {c['question']}")
    print("\n단계별 건수:", stage_counts(LOG))
    print("검색 적중률:", round(retrieval_hit_rate(LOG), 2))
    print("먼저 고칠 곳:", bottleneck(LOG))

    # ------------------------------------------------------------------ 자가 채점
    got = [diagnose(c) for c in LOG]
    want = ["ok", "chunking", "retrieval", "retrieval", "generation", "missing_content", "ok"]
    for c, g, w in zip(LOG, got, want):
        assert g == w, f"{c['question']!r} 의 진단은 {w!r} 여야 하는데 {g!r} 입니다"

    # 위쪽 단계가 먼저다: 답에 우연히 사실이 들어 있어도 검색이 못 찾았으면 retrieval 이다
    lucky = case("무료 배송 기준이 뭐예요?", "50,000원 이상", [3], "보통 50,000원 이상이면 무료입니다.")
    assert diagnose(lucky) == "retrieval", "위쪽 단계부터 따지세요. 근거 없이 맞힌 답은 검색 실패입니다"
    # 문서에 없으면 아래 단계가 어떻든 missing_content
    absent = case("주차 되나요?", "주차 2시간 무료", [0], "주차 2시간 무료입니다.")
    assert diagnose(absent) == "missing_content", "어느 문서에도 없는 사실은 missing_content 입니다"
    # 공백·줄바꿈 차이는 has 가 처리한다
    spaced = case("적립금은 언제 사라지나요?", "1년이 지나면", [3], "1년이  지나면 사라집니다")
    assert diagnose(spaced) == "ok", "글이 포함되는지는 has() 로 판단하세요 (in 연산자를 직접 쓰면 공백 차이에서 틀립니다)"
    # 청크 구성이 다르면 결과도 달라야 한다 (CHUNKS 를 직접 참조하지 말고 case["chunks"] 를 쓰세요)
    fixed = {**LOG[1], "chunks": DOCS, "retrieved": [0], "answer": "왕복 배송비 6,000원을 부담하셔야 합니다."}
    assert diagnose(fixed) == "ok", "case 안의 chunks / retrieved 를 사용하세요"

    counts = stage_counts(LOG)
    assert counts == {"missing_content": 1, "chunking": 1, "retrieval": 2, "generation": 1, "ok": 2}, f"단계별 건수가 다릅니다: {counts}"
    assert stage_counts([]) == {s: 0 for s in STAGES}, "기록이 없어도 다섯 단계가 모두 0 으로 들어 있어야 합니다"
    assert list(stage_counts(LOG[:1])) == STAGES, "키는 STAGES 순서로 다섯 개 모두 있어야 합니다"

    rate = retrieval_hit_rate(LOG)
    assert isinstance(rate, float) and abs(rate - 3 / 5) < 1e-9, (
        f"검색 적중률은 3/5 입니다 (찾을 수 있었던 5건 중 3건). 문서 누락·청킹 실패는 분모에서 뺍니다. 결과: {rate}"
    )
    assert retrieval_hit_rate([LOG[5]]) == 0.0, "분모가 0 이면 0.0 을 반환하세요"
    assert retrieval_hit_rate([LOG[0], LOG[6]]) == 1.0, "모두 찾았으면 1.0 입니다"

    assert bottleneck(LOG) == "retrieval", "실패가 가장 많은 단계를 고르세요"
    assert bottleneck([LOG[0], LOG[6]]) == "ok", "실패가 없으면 'ok' 입니다"
    assert bottleneck([LOG[1], LOG[4], LOG[0]]) == "chunking", "건수가 같으면 더 위쪽 단계를 고릅니다"
    assert bottleneck([LOG[4], LOG[4], LOG[5]]) == "generation", "ok 를 제외하고 건수가 가장 많은 단계를 고르세요"

    print("✅ 모든 테스트 통과!")
