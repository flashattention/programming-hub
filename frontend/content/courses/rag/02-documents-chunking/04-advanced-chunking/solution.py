"""실습: 부모-자식 인덱스, 자식 검색, 문장 윈도, contextual retrieval

1. build_index(md)
   마크다운을 '## ' 로 시작하는 절(부모)과 문장(자식)으로 나눕니다.
   - 부모: {"id": 정수, "title": 제목, "text": 절 본문}
     · '## ' 로 시작하는 줄마다 새 절을 시작합니다. '# ' 제목은 절이 아닙니다(무시).
     · text 는 그 절의 제목 줄을 뺀 나머지 줄을 "\n" 으로 이어 strip 한 것.
   - 자식: {"id": 정수, "text": 문장, "parent_id": 부모 id, "pos": 부모 안에서 0부터}
     · 절 본문을 줄 단위로 읽되, 코드 블록(``` 사이) 안의 줄은 건너뜁니다.
     · '#' 로 시작하는 줄, 표 구분선('|---|' 처럼 | - : 공백만 있는 줄)은 건너뜁니다.
       표의 내용 줄('| 채팅 상담 | ... |')은 자식으로 넣습니다.
     · 각 줄을 문장 종결(. ? !) 뒤 공백에서 나누고, 앞뒤 공백을 지운 뒤
       8자보다 긴 문장만 자식으로 넣습니다.
   - 부모 id 는 0부터, 자식 id 는 0부터 등장 순서대로 붙입니다.

2. search_children(children, question, encode, k=5)
   encode(글 리스트, kind="passage"|"query") 는 (n, d) 정규화 벡터를 돌려줍니다.
   자식 벡터 행렬과 질문 벡터의 내적을 점수로 삼아 큰 순서대로 k개 자식 id 를 돌려줍니다.
   (동점이면 id 가 작은 쪽이 앞)

3. search_parents(children, question, encode, k_children=5, max_parents=2)
   search_children 결과를 순서대로 훑어 parent_id 중복을 제거하고,
   처음 등장한 순서대로 max_parents 개의 부모 id 를 돌려줍니다.

4. window_text(children, child_id, k=1)
   같은 부모의 형제 문장을 pos 순으로 늘어놓고, child_id 의 앞 k개·뒤 k개를 포함해
   " " 로 이은 글을 돌려줍니다. 부모 경계를 넘지 않습니다.

5. contextual_text(doc_title, section_title, text, context="")
   "[doc_title > section_title] context text" 형태의 문자열을 만듭니다.
   context 가 비어 있으면 불필요한 공백 없이 "[doc_title > section_title] text" 가 됩니다.
"""

import re
from pathlib import Path

import numpy as np
from hublab import embed


def build_index(md: str) -> dict:
    parents: list[dict] = []
    children: list[dict] = []
    body: list[str] = []
    title: str | None = None

    def flush() -> None:
        if title is None:
            return
        pid = len(parents)
        parents.append({"id": pid, "title": title, "text": "\n".join(body).strip()})
        pos = 0
        in_code = False
        for line in body:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code = not in_code
                continue
            if in_code or not stripped or stripped.startswith("#"):
                continue
            if "|" in stripped and re.fullmatch(r"[|\s:\-]+", stripped):
                continue                          # 표 구분선
            for sentence in re.split(r"(?<=[.?!])\s+", stripped):
                sentence = sentence.strip()
                if len(sentence) > 8:
                    children.append({"id": len(children), "text": sentence, "parent_id": pid, "pos": pos})
                    pos += 1

    for line in md.splitlines():
        if line.startswith("## "):
            flush()
            title, body = line[3:].strip(), []
        elif title is not None:
            body.append(line)
    flush()
    return {"parents": parents, "children": children}


def search_children(children: list[dict], question: str, encode, k: int = 5) -> list[int]:
    if not children:
        return []
    vectors = encode([c["text"] for c in children], kind="passage")
    q = encode([question], kind="query")[0]
    scores = vectors @ q
    return [int(i) for i in np.argsort(-scores, kind="stable")[:k]]


def search_parents(children: list[dict], question: str, encode, k_children: int = 5, max_parents: int = 2) -> list[int]:
    seen: list[int] = []
    for child_id in search_children(children, question, encode, k_children):
        pid = children[child_id]["parent_id"]
        if pid not in seen:
            seen.append(pid)
        if len(seen) == max_parents:
            break
    return seen


def window_text(children: list[dict], child_id: int, k: int = 1) -> str:
    child = children[child_id]
    siblings = sorted((c for c in children if c["parent_id"] == child["parent_id"]), key=lambda c: c["pos"])
    idx = next(i for i, c in enumerate(siblings) if c["id"] == child_id)
    lo, hi = max(0, idx - k), min(len(siblings), idx + k + 1)
    return " ".join(c["text"] for c in siblings[lo:hi])


def contextual_text(doc_title: str, section_title: str, text: str, context: str = "") -> str:
    body = f"{context} {text}".strip()
    return f"[{doc_title} > {section_title}] {body}".strip()


def mock_encode(texts, kind: str = "passage"):
    """채점용 해시 임베딩. 글자 n-gram 겹침만 본다(의미 유사도는 아님)."""
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    md = Path("data/policy.md").read_text(encoding="utf-8")
    index = build_index(md)
    print(f"부모 {len(index['parents'])}개, 자식 {len(index['children'])}개")
    for pid in search_parents(index["children"], "포장 뜯으면 반품되나요?", mock_encode):
        print("부모:", index["parents"][pid]["title"])

    # ------------------------------------------------------------------ 자가 채점
    toy = """# 정책
## 1. 반품
상품은 7일 이내에 반품할 수 있습니다. 포장을 뜯으면 반품이 어렵습니다.
- 내용 확인을 위한 포장 훼손은 예외입니다.
## 2. 환불
환불은 영업일 기준 3일 이내에 처리됩니다.
"""
    idx = build_index(toy)
    parents, children = idx["parents"], idx["children"]
    assert [p["title"] for p in parents] == ["1. 반품", "2. 환불"], f"'## ' 절만 부모입니다: {[p['title'] for p in parents]}"
    assert [p["id"] for p in parents] == [0, 1] and [c["id"] for c in children] == list(range(len(children))), "id 는 0부터 순서대로"
    assert "7일 이내" in parents[0]["text"] and not parents[0]["text"].startswith("##"), "부모 text 는 제목 줄을 뺀 본문입니다"
    assert len(children) == 4, f"문장 4개가 자식이 되어야 합니다(8자 초과): {[c['text'] for c in children]}"
    assert children[0]["text"] == "상품은 7일 이내에 반품할 수 있습니다.", children[0]["text"]
    assert children[2]["text"].startswith("- 내용 확인"), "목록 항목도 자식입니다"
    assert [c["pos"] for c in children[:3]] == [0, 1, 2], "pos 는 부모 안에서 0부터 연속입니다"
    assert [c["parent_id"] for c in children] == [0, 0, 0, 1], "자식은 올바른 부모를 가리켜야 합니다"

    code = "## 설치\n```bash\n# 주석\npip install x\n```\n실행은 아래와 같습니다.\n"
    ci = build_index(code)
    assert [c["text"] for c in ci["children"]] == ["실행은 아래와 같습니다."], "코드 블록 안의 줄은 자식이 아닙니다"
    table = "## 문의\n| 채널 | 시간 |\n|---|---|\n| 채팅 | 8시~22시 |\n"
    ti = build_index(table)
    assert [c["text"] for c in ti["children"]] == ["| 채널 | 시간 |", "| 채팅 | 8시~22시 |"], "표 내용 줄은 자식, 구분선은 제외"

    hits = search_children(children, "환불은 언제 되나요?", mock_encode, k=2)
    assert hits and children[hits[0]]["text"].startswith("환불은"), f"질문과 겹치는 자식이 1위여야 합니다: {hits}"
    assert len(search_children(children, "환불", mock_encode, k=99)) == len(children), "k 가 자식 수보다 크면 있는 만큼만 돌려줍니다"
    assert children[hits[0]]["parent_id"] == 1, "1위는 환불 절의 자식이어야 합니다"

    pids = search_parents(children, "반품 포장", mock_encode, k_children=4, max_parents=2)
    assert pids == [0, 1], f"부모는 처음 등장 순서대로 중복 없이: {pids}"
    assert search_parents(children, "반품 포장", mock_encode, k_children=4, max_parents=1) == [0], "max_parents 를 지키세요"

    assert window_text(children, 0, 1) == "상품은 7일 이내에 반품할 수 있습니다. 포장을 뜯으면 반품이 어렵습니다.", (
        f"앞 문장이 없으면 뒤 한 문장만 붙습니다: {window_text(children, 0, 1)}"
    )
    assert window_text(children, 2, 1) == "포장을 뜯으면 반품이 어렵습니다. - 내용 확인을 위한 포장 훼손은 예외입니다.", (
        f"마지막 문장이면 앞 한 문장만 붙입니다: {window_text(children, 2, 1)}"
    )
    assert "환불" not in window_text(children, 2, 5), "윈도는 부모 경계를 넘지 않습니다"
    assert window_text(children, 3, 1) == "환불은 영업일 기준 3일 이내에 처리됩니다.", "형제가 하나면 그 문장만 나옵니다"

    got = contextual_text("한빛마켓 정책", "2. 환불", "3일 이내 처리됩니다.", "환불 처리 기간을 설명합니다.")
    assert got == "[한빛마켓 정책 > 2. 환불] 환불 처리 기간을 설명합니다. 3일 이내 처리됩니다.", got
    assert contextual_text("정책", "1. 반품", "7일 이내입니다.") == "[정책 > 1. 반품] 7일 이내입니다.", "context 가 없으면 공백을 남기지 않습니다"

    policy = build_index(Path("data/policy.md").read_text(encoding="utf-8"))
    assert len(policy["parents"]) == 6, f"data/policy.md 는 '## ' 절 6개입니다: {len(policy['parents'])}"
    assert all(c["parent_id"] in {p["id"] for p in policy["parents"]} for c in policy["children"]), "모든 자식의 부모가 존재해야 합니다"
    assert all(c["text"] and not c["text"].startswith(("#", "```")) for c in policy["children"]), "자식에 제목·코드 줄이 들어가면 안 됩니다"
    assert any("채팅 상담" in c["text"] for c in policy["children"]), "표 내용도 검색 대상이어야 합니다"

    print("✅ 모든 테스트 통과!")
