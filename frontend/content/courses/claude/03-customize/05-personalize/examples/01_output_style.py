"""출력 스타일이 응답을 어떻게 바꾸는지 작은 규칙으로 흉내 냅니다.

같은 리뷰 초안에 '기본'과 '간결' 스타일을 적용해, 첫 문장·목록 개수·표 사용이
어떻게 달라지는지 비교합니다. 실제 Claude 의 시스템 프롬프트를 재현하는 것은 아닙니다.
"""

from __future__ import annotations

DRAFT = """물론입니다! 주문 목록 페이지네이션 구현을 살펴보았습니다.
전반적으로 잘 작성되어 있지만 몇 가지 개선할 점이 있습니다.

- 커서 인코딩이 두 곳에서 서로 다르게 구현되어 있습니다.
- limit 의 상한 검사가 API 계층에만 있습니다.
- 테스트가 빈 결과를 다루지 않습니다.
- 로그에 주문 ID 가 남지 않습니다.
- 문서의 예시 응답이 실제와 다릅니다.

자세한 내용이 필요하시면 말씀해 주세요."""


def apply_concise(text: str) -> str:
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    bullets = [line for line in lines if line.startswith("- ")]
    return "\n".join(
        [
            "결론: 커서 인코딩을 한 곳으로 모으고 limit 검사를 저장소 계층으로 옮겨야 합니다.",
            "",
            *bullets[:3],
            "",
            f"(원문 {len(bullets)}개 항목 중 핵심 3개만 유지)",
        ]
    )


print("== 기본 스타일 ==")
print(DRAFT)
print("\n== 간결 스타일 ==")
print(apply_concise(DRAFT))
print("\n관찰:")
print("- 인사말과 마무리 문장이 사라졌습니다.")
print("- 목록이 5개에서 3개로 줄었습니다.")
print("- 첫 문장이 '무엇을 해야 하는가'를 말합니다.")
print("- 비교가 아니라서 표를 쓰지 않았습니다. 표는 항목이 여러 속성을 가질 때만 씁니다.")
