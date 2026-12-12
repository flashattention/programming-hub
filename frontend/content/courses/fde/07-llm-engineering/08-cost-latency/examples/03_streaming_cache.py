"""스트리밍·프롬프트 캐시·재시도 — 체감 지연과 비용을 함께 다룹니다.

- llm.stream 으로 조각을 받아 첫 조각까지의 체감 지연을 줄입니다(여기서는 시간 대신 조각 수를 셉니다).
- 안정적인 앞부분을 캐시 가능한 형태로 분리해 반복 비용을 줄입니다.
- 재시도 백오프 일정과 간단한 회로 차단기를 계산합니다.
"""

from __future__ import annotations

import hashlib

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")
ANSWER = "HB-8001은 배송 중이며, 12월 11일 09:20에 인천 허브를 출발했습니다."

print("스트리밍")
pieces = list(llm.stream("HB-8001 상태 알려 줘", mock=ANSWER))
print("  조각 수:", len(pieces))
print("  첫 조각:", repr(pieces[0]))
print("  마지막 조각:", repr(pieces[-1]))
assert len(pieces) > 1, "스트리밍은 여러 조각으로 나옵니다"
assert "".join(pieces) == ANSWER, "조각을 합치면 원문이어야 합니다"
assert pieces[0].strip(), "첫 조각이 즉시 와야 체감 지연이 줄어듭니다"

print("\n프롬프트 캐시")
STABLE_PREFIX = (
    "# 역할\n당신은 한빛물류 배송 상담원입니다.\n"
    "# 규칙\n- 도구 결과에 없는 내용은 추측하지 않습니다.\n- 답변은 두 문장 이내입니다.\n"
    "# 자주 쓰는 정책\n- 배송 조회는 송장번호로 앱에서 확인합니다.\n- 제주는 추가 배송비 3,000원입니다.\n"
)
questions = ["HB-8001 어디쯤인가요?", "HB-8002는 언제 오나요?", "제주 배송비는 얼마인가요?"]


def prefix_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def build_prompt(question: str) -> str:
    return f"{STABLE_PREFIX}\n# 질문\n{question}"


hashes = {prefix_hash(STABLE_PREFIX) for _ in questions}
print("  안정 접두사 해시:", prefix_hash(STABLE_PREFIX), "| 요청 수:", len(questions))
print("  캐시 가능 토큰:", len(ENC.encode(STABLE_PREFIX)))
print("  질문별 추가 토큰:", [len(ENC.encode(q)) for q in questions])

assert len(hashes) == 1, "같은 접두사는 모든 요청에서 동일해야 캐시가 맞습니다"
cacheable = len(ENC.encode(STABLE_PREFIX))
full_tokens = sum(len(ENC.encode(build_prompt(q))) for q in questions)
print(f"  전체 입력 {full_tokens}토큰 중 {cacheable * len(questions)}토큰이 캐시 후보")

# 실제 응답도 동일한 접두사로 호출합니다.
for question in questions:
    response = llm.chat(build_prompt(question), mock=f"[Mock] {question}에 대한 안내입니다.")
    assert response.text.startswith("[Mock]")

print("\n재시도 백오프")


def backoff_schedule(attempts: int, base: float = 0.5, cap: float = 8.0) -> list[float]:
    return [min(cap, base * (2**i)) for i in range(attempts)]


schedule = backoff_schedule(5)
print("  대기 시간(초):", schedule)
assert schedule == [0.5, 1.0, 2.0, 4.0, 8.0]
assert backoff_schedule(5, base=1.0, cap=3.0) == [1.0, 2.0, 3.0, 3.0, 3.0]

print("\n회로 차단기")


class CircuitBreaker:
    def __init__(self, threshold: int = 3) -> None:
        self.threshold = threshold
        self.failures = 0
        self.open = False

    def call(self, fn):
        if self.open:
            raise RuntimeError("회로가 열려 있어 호출하지 않습니다")
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.failures >= self.threshold:
                self.open = True
            raise
        self.failures = 0
        return result

    def reset(self) -> None:
        self.failures = 0
        self.open = False


calls = 0


def failing():
    global calls
    calls += 1
    raise TimeoutError("upstream timeout")


breaker = CircuitBreaker(threshold=2)
for _ in range(2):
    try:
        breaker.call(failing)
    except TimeoutError:
        pass

print("  연속 실패 후 open:", breaker.open, "| 실제 호출 수:", calls)
assert breaker.open is True and calls == 2

try:
    breaker.call(failing)
except RuntimeError as error:
    print("  열린 상태 호출 차단:", error)
else:
    raise AssertionError("회로가 열려 있으면 호출하지 않아야 합니다")
assert calls == 2

breaker.reset()
print("  reset 후 open:", breaker.open)

print("\n정리")
print("- 스트리밍은 첫 조각을 빨리 보여 주지만 총 생성 시간을 없애지는 않습니다.")
print("- 프롬프트 캐시는 안정적인 앞부분을 그대로 유지할 때 효과가 큽니다.")
print("- 재시도는 지수 백오프와 상한을 두고, 반복 실패는 회로 차단기로 격리합니다.")
