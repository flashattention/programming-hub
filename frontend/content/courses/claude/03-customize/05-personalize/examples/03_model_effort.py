"""작업 성격에 따라 모델과 effort 를 고르는 연습.

실제 가격을 단정하지 않기 위해 비용은 '상대 지수'로만 표시합니다.
effort 가 높을수록 추론 토큰과 대기 시간이 늘어난다는 관계를 보여 주는 예시입니다.
"""

from __future__ import annotations

from dataclasses import dataclass

EFFORT_COST = {"low": 1, "medium": 2, "high": 4, "xhigh": 6, "max": 8}


@dataclass
class Task:
    name: str
    kind: str
    model: str
    effort: str
    reason: str


TASKS = [
    Task("오타 12개 수정", "기계적", "haiku", "low", "판단이 거의 없고 검증이 쉽다"),
    Task("주문 목록에 필터 추가", "일상 구현", "sonnet", "medium", "기존 패턴을 따르면 된다"),
    Task("환불 상태 머신 재설계", "설계", "opus", "high", "여러 경계 조건의 trade-off"),
    Task("간헐적 중복 결제 버그", "미지의 원인", "opus", "xhigh", "가설을 세우고 로그를 대조"),
    Task("고객 문의 500건 분류", "대량 처리", "haiku", "low", "처리량이 품질보다 중요"),
    Task("레거시 모듈 의존성 정리", "큰 리팩터링", "opus", "high", "호출 그래프와 호환성 판단"),
]


def index(task: Task) -> int:
    base = {"haiku": 1, "sonnet": 2, "opus": 4}.get(task.model, 3)
    return base * EFFORT_COST[task.effort]


print(f"{'작업':<26} {'모델':<7} {'effort':<7} {'상대 비용':<9} 이유")
print("-" * 92)
for task in TASKS:
    print(f"{task.name:<26} {task.model:<7} {task.effort:<7} {index(task):<9} {task.reason}")

print("\n읽는 법:")
print("- 상대 비용은 모델 크기 × effort 지수입니다. 실제 청구 금액이 아닙니다.")
print("- 가장 비싼 선택이 가장 좋은 답은 아닙니다. 작업에 필요한 만큼만 씁니다.")
print("- 같은 작업이라도 실패가 반복되면 effort 를 올리고, 원인을 좁힌 뒤 다시 낮춥니다.")
print("- 세션 중에는 /model 과 /effort 로 바꿀 수 있습니다.")
