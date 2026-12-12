"""프롬프트를 버전으로 관리하고 같은 평가셋으로 비교합니다.

- 템플릿은 파일 대신 문자열로 두지만, 이름·버전·변경 이유·해시를 함께 기록합니다.
- 렌더할 때 필요한 변수가 빠지면 조용히 빈 문자열을 넣지 않고 오류를 냅니다.
- 버전별 응답을 Mock 으로 지정해, 형식·필수 문구를 기준으로 통과율을 계산합니다.
"""

from __future__ import annotations

import difflib
import hashlib
import re
from dataclasses import dataclass

from hublab import llm

PLACEHOLDER = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


@dataclass(frozen=True)
class PromptVersion:
    name: str
    version: int
    template: str
    notes: str

    def variables(self) -> set[str]:
        return set(PLACEHOLDER.findall(self.template))

    def render(self, **values: str) -> str:
        required = self.variables()
        missing = required - values.keys()
        extra = values.keys() - required
        if missing:
            raise ValueError(f"빠진 변수: {sorted(missing)}")
        if extra:
            raise ValueError(f"쓰이지 않는 변수: {sorted(extra)}")
        text = self.template
        for key in required:
            text = text.replace("{" + key + "}", str(values[key]))
        if PLACEHOLDER.search(text):
            raise ValueError("렌더 후에도 치환되지 않은 변수가 남아 있습니다")
        return text

    def digest(self) -> str:
        return hashlib.sha256(self.template.encode("utf-8")).hexdigest()[:12]


class PromptRegistry:
    def __init__(self) -> None:
        self._items: dict[str, list[PromptVersion]] = {}

    def register(self, prompt: PromptVersion) -> None:
        versions = self._items.setdefault(prompt.name, [])
        if any(v.version == prompt.version for v in versions):
            raise ValueError(f"{prompt.name} v{prompt.version} 이 이미 있습니다")
        versions.append(prompt)
        versions.sort(key=lambda v: v.version)

    def get(self, name: str, version: int | None = None) -> PromptVersion:
        versions = self._items.get(name)
        if not versions:
            raise KeyError(name)
        if version is None:
            return versions[-1]
        for item in versions:
            if item.version == version:
                return item
        raise KeyError(f"{name} v{version}")

    def history(self, name: str) -> list[PromptVersion]:
        return list(self._items.get(name, []))


registry = PromptRegistry()

V1 = PromptVersion(
    name="classify",
    version=1,
    template=(
        "고객 문의를 분류하세요.\n"
        "문의: {question}\n"
        "라벨: 배송, 반품, 결제, 기타 중 하나\n"
        "설명도 한 줄 써 주세요."
    ),
    notes="최초 버전. 라벨 외 설명을 허용해 파싱이 자주 깨짐",
)

V2 = PromptVersion(
    name="classify",
    version=2,
    template=(
        "# 역할\n당신은 한빛물류 문의 분류기입니다.\n\n"
        "# 목표\n문의를 네 라벨 중 하나로 분류합니다.\n\n"
        "# 제약\n- 설명 문장을 붙이지 않습니다.\n- 배송과 반품이 겹치면 반품을 고릅니다.\n\n"
        "# 입력\n<inquiry>\n{question}\n</inquiry>\n\n"
        "# 출력 형식\n{\"label\": \"배송|반품|결제|기타\"} 만 출력합니다."
    ),
    notes="출력 형식을 JSON 하나로 고정하고 경계 태그를 추가",
)

registry.register(V1)
registry.register(V2)

print("등록된 버전:", [(v.version, v.digest(), v.notes) for v in registry.history("classify")])

question = "받은 상품이 깨졌는데 배송비도 환불되나요?"
print("\nV2 렌더 결과")
print(registry.get("classify", 2).render(question=question))

print("\nV1 → V2 변경점")
diff = difflib.unified_diff(
    V1.template.splitlines(),
    V2.template.splitlines(),
    fromfile="v1",
    tofile="v2",
    lineterm="",
)
print("\n".join(diff))

# ---------------------------------------------------------------- 평가
CASES = [
    ("배송이 너무 늦어요", '{"label": "배송", "reason": "지연"}', '{"label": "배송"}', "배송"),
    ("상품이 깨져서 왔어요", "반품입니다. 교환해 드릴게요.", '{"label": "반품"}', "반품"),
    ("결제가 두 번 됐어요", "결제 문의로 보입니다.", '{"label": "결제"}', "결제"),
    ("앱 로그인이 안 됩니다", "기타 문의입니다.", '{"label": "기타"}', "기타"),
]


def contains_only_label(text: str, label: str) -> bool:
    labels = {"배송", "반품", "결제", "기타"}
    found = {x for x in labels if x in text}
    return found == {label}


def evaluate(version: PromptVersion, mock_index: int) -> tuple[int, list[str]]:
    passed = 0
    failures = []
    for case in CASES:
        question, mock_v1, mock_v2, expected = case
        response = llm.chat(version.render(question=question), mock=(mock_v1, mock_v2)[mock_index])
        ok = contains_only_label(response.text, expected)
        passed += ok
        if not ok:
            failures.append(f"{question} -> {response.text!r}")
    return passed, failures


v1_pass, v1_fail = evaluate(V1, 0)
v2_pass, v2_fail = evaluate(V2, 1)
print(f"\nV1 통과 {v1_pass}/{len(CASES)}  실패: {v1_fail}")
print(f"V2 통과 {v2_pass}/{len(CASES)}  실패: {v2_fail}")

GATE = 0.75
print(f"\n배포 게이트(통과율 {GATE:.0%} 이상, V1 이상): ", end="")
if v2_pass / len(CASES) >= GATE and v2_pass >= v1_pass:
    print("통과")
else:
    print("보류")

print("\n정리")
print("- 프롬프트를 버전과 해시로 남기면 어떤 답변이 어느 버전에서 나왔는지 추적할 수 있습니다.")
print("- 렌더 시 빠진 변수는 조용히 넘기지 말고 즉시 오류를 냅니다.")
print("- 새 버전은 같은 평가셋으로 비교하고, 게이트를 통과할 때만 배포합니다.")
