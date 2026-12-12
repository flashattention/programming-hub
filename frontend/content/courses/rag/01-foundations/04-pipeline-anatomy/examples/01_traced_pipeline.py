"""파이프라인에 '계기판' 달기 — 색인 경로와 질의 경로의 각 단계가 무엇을 받아 무엇을 내놓는지 기록한다.

3강의 NaiveRAG 와 같은 일을 하지만, 단계마다 입력·출력·걸린 시간을 남긴다.
답이 틀렸을 때 이 기록(트레이스)이 있어야 어느 단계를 볼지 알 수 있다.
"""

import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from hublab import embed, llm

SYSTEM = "주어진 자료에 근거해서만 답한다. 자료에 답이 없으면 모른다고 말한다."
trace: list[dict] = []


@contextmanager
def stage(path: str, name: str):
    """with 블록 하나가 단계 하나다. 블록 안에서 rec['out'] 에 결과 요약을 적는다."""
    rec = {"path": path, "stage": name, "out": ""}
    t0 = time.perf_counter()
    yield rec
    rec["ms"] = (time.perf_counter() - t0) * 1000
    trace.append(rec)


def show(title: str) -> None:
    print(f"\n{title}")
    for r in trace:
        print(f"  [{r['path']}] {r['stage']:<9} {r['ms']:>7.1f}ms  {r['out']}")
    trace.clear()


# ================================================================ 색인 경로 (오프라인)
with stage("색인", "1.로딩") as r:
    raw = Path("data/handbook.txt").read_text(encoding="utf-8")
    r["out"] = f"파일 1개 → 글자 {len(raw)}자"

with stage("색인", "2.파싱") as r:
    # 텍스트 파일이라 할 일이 거의 없다. PDF·HTML 이라면 여기서 본문·표·제목을 뽑아낸다.
    text = raw.strip()
    r["out"] = "텍스트 그대로 (PDF/HTML 이면 가장 손이 많이 가는 단계)"

with stage("색인", "3.청킹") as r:
    chunks = [c.strip() for c in text.split("\n\n") if len(c.strip()) >= 40]
    r["out"] = f"청크 {len(chunks)}개, 길이 {min(map(len, chunks))}~{max(map(len, chunks))}자"

with stage("색인", "4.임베딩") as r:
    vectors = embed.encode(chunks)
    r["out"] = f"행렬 {vectors.shape}"

with stage("색인", "5.저장") as r:
    index = {"chunks": chunks, "vectors": vectors, "model": "multilingual-e5-small"}  # 실제로는 벡터 DB
    r["out"] = f"메모리 인덱스 ({vectors.nbytes / 1024:.0f} KB) + 어떤 모델로 만들었는지 기록"

show("■ 색인 경로 — 문서가 추가·수정될 때만 실행")


# ================================================================ 질의 경로 (온라인)
def answer(question: str, k: int = 3) -> str:
    with stage("질의", "1.질문 처리") as r:
        query = question.strip()  # 재작성·분해·라우팅이 들어갈 자리
        r["out"] = repr(query)

    with stage("질의", "2.임베딩") as r:
        q = embed.encode(query, kind="query")[0]
        r["out"] = f"벡터 {q.shape}"

    with stage("질의", "3.검색") as r:
        scores = index["vectors"] @ q
        top = np.argsort(-scores)[:k]
        r["out"] = ", ".join(f"{index['chunks'][i].splitlines()[0]} {scores[i]:.3f}" for i in top)

    with stage("질의", "4.컨텍스트") as r:
        context = "\n\n".join(f"[{n}] {index['chunks'][i]}" for n, i in enumerate(top, start=1))
        prompt = f"자료:\n{context}\n\n질문: {query}"  # 리랭킹·중복 제거·압축이 들어갈 자리
        r["out"] = f"프롬프트 {len(prompt)}자"

    with stage("질의", "5.생성") as r:
        res = llm.chat(prompt, system=SYSTEM)
        r["out"] = f"입력 {res.usage['input_tokens']} 토큰 → 출력 {res.usage['output_tokens']} 토큰"
    return res.text


for q in ["제주도 배송비는 얼마인가요?", "적립금은 언제 사라지나요?"]:
    a = answer(q)
    show(f"■ 질의 경로 — {q}")
    print("  답:", a)

print("""
읽는 법
 - 색인 경로는 느려도 된다(한 번만 한다). 질의 경로는 사용자가 기다리므로 단계별 시간이 곧 응답 시간이다.
 - 첫 질의의 임베딩이 유독 느리다면 모델을 처음 불러오는 시간이다. 서비스에서는 미리 불러 둔다.
 - 실제 LLM 을 쓰면 '5.생성'이 전체 시간의 대부분을 차지한다(Mock 은 즉시 답한다).
 - 3번 줄(검색 결과)이 가장 자주 들여다보게 되는 줄이다. 정답 청크가 거기 없으면 뒤 단계는 볼 필요도 없다.""")
