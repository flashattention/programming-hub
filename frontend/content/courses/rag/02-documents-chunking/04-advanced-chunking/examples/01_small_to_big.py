"""small-to-big — '찾는 단위' 와 '보여 주는 단위' 를 나눈다.

작은 조각(문장)은 질문과 정확히 맞물려 찾기 쉽지만, 혼자서는 맥락이 부족하다.
큰 조각(절)은 맥락이 충분하지만, 여러 사실이 섞여 벡터가 흐려진다.
→ 작은 조각으로 찾고, 그 조각이 속한 큰 조각(부모)이나 주변 문장(윈도)을 모델에게 보여 준다.
"""

import re
from pathlib import Path

import numpy as np
from hublab import embed

md = Path("data/policy.md").read_text(encoding="utf-8")

# ------------------------------------------------------------ 1. 부모(절)와 자식(문장) 만들기
parents = []  # [{"title", "text"}]
for block in re.split(r"\n(?=#{2,3} )", md):  # ## / ### 제목에서 나눈다 (앞 강의의 구조 기반 분할을 간단히)
    lines = block.strip().splitlines()
    body = "\n".join(lines[1:]).strip()
    if body and lines[0].startswith("##"):
        parents.append({"title": lines[0].lstrip("# ").strip(), "text": body})

children = []  # [{"text", "parent", "pos"}] — pos 는 부모 안에서 몇 번째 문장인지
for pid, p in enumerate(parents):
    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+|\n+", p["text"])]
    sents = [s for s in sents if len(s) > 8 and not s.startswith(("```", "|", "#", "curl"))]  # 코드·표 줄은 자식에서 뺀다
    for pos, s in enumerate(sents):
        children.append({"text": s, "parent": pid, "pos": pos})

print(f"[1] 부모(절) {len(parents)}개, 자식(문장) {len(children)}개. 색인에는 자식만 넣는다.")
child_vecs = embed.encode([c["text"] for c in children])


def search_children(question: str, k: int) -> list[int]:
    q = embed.encode(question, kind="query")[0]
    return list(np.argsort(-(child_vecs @ q))[:k])


# ------------------------------------------------------------ 2. 자식만 보여 주면 무엇이 문제인가
question = "포장 뜯으면 반품 안 되나요?"
top = search_children(question, 3)
print(f"\n[2] 질문: {question}")
print("    자식 검색 1위:", children[top[0]]["text"])
print("    → '다만' 으로 시작한다. 무엇에 대한 예외인지(포장을 뜯어 가치가 떨어지면 반품 불가)가 이 문장에는 없다.")
print("      이 문장만 받은 모델은 '포장을 뜯어도 반품할 수 있다' 고 답하기 쉽다. 정확히 찾았지만 맥락이 부족하다.")

# ------------------------------------------------------------ 3. 부모를 보여 준다 (small-to-big / parent document retrieval)


def small_to_big(question: str, k_children: int = 5, max_parents: int = 2) -> list[int]:
    seen: list[int] = []
    for ci in search_children(question, k_children):  # 자식 순위대로 훑으며
        pid = children[ci]["parent"]
        if pid not in seen:  # 같은 부모는 한 번만
            seen.append(pid)
        if len(seen) == max_parents:
            break
    return seen


print("\n[3] small-to-big: 자식으로 찾고 부모(절 전체)를 돌려준다")
top5 = search_children(question, 5)
print("    자식 상위 5개의 부모:", [parents[children[i]["parent"]]["title"] for i in top5])
pids = small_to_big(question)
print("    중복을 뺀 부모 2개 :", [parents[p]["title"] for p in pids])
print("    모델이 받는 1순위 부모 ↓\n")
print("    " + parents[pids[0]]["text"].replace("\n", "\n    "))
print("\n    같은 부모의 자식이 여러 개 걸리면 부모는 한 번만 넣는다. 안 그러면 같은 절이 프롬프트에 두세 번 들어간다.")

# ------------------------------------------------------------ 4. 문장 윈도: 부모 대신 앞뒤 문장만


def sentence_window(ci: int, k: int = 1) -> str:
    c = children[ci]
    sib = [x for x in children if x["parent"] == c["parent"]]  # 같은 절의 문장만 (절 경계를 넘지 않는다)
    lo, hi = max(0, c["pos"] - k), min(len(sib), c["pos"] + k + 1)
    return " ".join(x["text"] for x in sib[lo:hi])


q2 = "쿠폰 쓴 주문을 일부만 반품하면 쿠폰은 어떻게 돼요?"
best = search_children(q2, 1)[0]
print(f"\n[4] 문장 윈도 (k=1) — 질문: {q2}")
print("    찾은 문장 :", children[best]["text"][:60], "…")
print("    윈도 결과:", sentence_window(best, 1)[:90], "…")

# ------------------------------------------------------------ 5. 무엇을 얼마나 보여 주는가
print("\n[5] 같은 질문에 모델이 받는 글의 양")
print(f"    자식(문장)만      : {len(children[best]['text']):>4}자")
print(f"    문장 윈도 (k=1)   : {len(sentence_window(best, 1)):>4}자")
print(f"    부모(절)          : {len(parents[children[best]['parent']]['text']):>4}자")
print("    찾는 정밀도는 그대로(자식으로 찾는다) 두고, 보여 주는 맥락의 양만 고른다. 이것이 small-to-big 의 요점이다.")
