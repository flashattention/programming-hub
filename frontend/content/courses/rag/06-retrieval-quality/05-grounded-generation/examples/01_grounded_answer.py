"""근거 기반 답변 생성과 기본 검증.

프롬프트에 근거와 규칙을 넣고, Mock LLM 답변의 인용·숫자를 검사한다.
"""

import re

from hublab import llm

CONTEXTS = {
    1: {"source": "doc-101#c2", "title": "반품 정책",
        "text": "반품은 수령 후 7일 이내에 신청할 수 있습니다. 반품 배송비는 왕복 6,000원입니다."},
    2: {"source": "doc-204#c0", "title": "환불 처리 안내",
        "text": "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다."},
}
QUESTION = "반품하고 환불받는 데 얼마나 걸리나요?"


def build_prompt(question, contexts):
    evidence = "\n\n".join(
        f"[{n}] source={c['source']} title={c['title']}\n{c['text']}" for n, c in contexts.items()
    )
    return f"""[역할]
사내 정책 문서를 근거로 답하는 어시스턴트다.

[근거]
{evidence}

[규칙]
- 근거에 있는 내용만 사용한다.
- 모든 사실 주장 뒤에 [번호]를 붙인다.
- 근거에 없는 숫자·날짜·정책명을 쓰지 않는다.
- 근거에 없으면 "제공된 근거로는 알 수 없습니다"라고 답한다.

[질문]
{question}"""


mock_answer = (
    "반품은 수령 후 7일 이내에 신청할 수 있습니다 [1]. "
    "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다 [2]. "
    "반품 배송비는 6,500원입니다 [3]."
)
response = llm.chat(build_prompt(QUESTION, CONTEXTS), mock=mock_answer)
answer = response.text

print("[1] 프롬프트 (일부)")
print(build_prompt(QUESTION, CONTEXTS)[:420], "...\n")
print("[2] 답변")
print(" ", answer)

CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
numbers = re.compile(r"\d[\d,]*")


def cited(answer):
    out = []
    for group in CITE.findall(answer):
        out.extend(int(n.strip()) for n in group.split(","))
    return out


cites = cited(answer)
unknown = [n for n in cites if n not in CONTEXTS]
print("\n[3] 기본 검증")
print("  인용 번호:", cites)
print("  존재하지 않는 인용:", unknown)

for n in sorted(set(cites)):
    if n in CONTEXTS:
        found = numbers.findall(CONTEXTS[n]["text"])
        print(f"  [{n}] 근거의 숫자: {found}")

claim_bad = "반품 배송비는 6,500원입니다 [3]."
print("  문제 문장:", claim_bad)
print("  → [3]은 컨텍스트에 없고, 6,500원은 근거의 6,000원과 다르다.")

print("""
[읽을 것]
 - '근거만 사용' 규칙만으로는 부족하다. 답변에 없는 인용 [3]과 변조된 숫자가 나왔다.
 - 인용 번호 존재 검사와 숫자 대조는 규칙으로 빠르게 잡을 수 있다.
 - 번호가 존재해도 내용이 맞는지는 별도 검증이 필요하다(다음 예제).
 - 검증 실패 시 재생성 또는 기권으로 이어져야 한다. 그냥 사용자에게 보내면 안 된다.""")
