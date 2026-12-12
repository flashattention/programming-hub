"""메인 대화와 서브에이전트의 컨텍스트가 어떻게 분리되는지 재현합니다.

토큰 수는 이해를 돕기 위한 대략적인 예시입니다. 실제 값은 파일 크기와 모델에 따라 다릅니다.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Context:
    name: str
    tokens: int = 0
    items: list[str] = field(default_factory=list)
    limit: int = 200_000

    def add(self, label: str, tokens: int) -> None:
        self.tokens += tokens
        self.items.append(f"{label} (+{tokens:,} 토큰)")

    def show(self) -> None:
        print(f"[{self.name}] {self.tokens:,} / {self.limit:,} 토큰 ({self.tokens / self.limit:.1%})")
        for item in self.items:
            print("  -", item)


main = Context("메인 대화")
sub = Context("서브에이전트")

main.add("사용자 요청", 120)
main.add("계획·결정", 800)

print("위임 전")
main.show()
print()

# 서브에이전트는 파일을 많이 읽지만, 그 내용은 자기 컨텍스트에만 남는다.
for i in range(12):
    sub.add(f"src/orders/module_{i:02d}.py 읽기", 900)
sub.add("테스트 40개 출력", 4_500)
sub.add("관련 없는 문서 8개", 3_200)

report = (
    "재시도 루프는 src/orders/retry.py:31 의 schedule_retry 에서 시작합니다. "
    "호출자는 src/orders/payment.py:88 하나입니다. 테스트는 tests/orders/test_retry.py 에 있습니다."
)
main.add("서브에이전트 보고", 60)
main.items[-1] = "서브에이전트 보고: " + report

print("서브에이전트가 읽은 것 (메인에는 들어오지 않음)")
sub.show()
print()

print("위임 후 메인 대화")
main.show()
print()

saved = sub.tokens - 60
print("메인 컨텍스트에 들어온 것은 보고 60토큰뿐입니다.")
print(f"탐색 과정 {saved:,}토큰은 서브에이전트 컨텍스트에 남았습니다.")
print()
print("주의: 서브에이전트도 자기 컨텍스트 한도 안에서 일합니다.")
print("      파일이 너무 많으면 탐색 범위를 좁혀 위임하거나 여러 번 나눠 맡깁니다.")
