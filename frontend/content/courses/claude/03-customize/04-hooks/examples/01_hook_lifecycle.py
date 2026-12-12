"""한 번의 도구 호출에서 훅이 끼어드는 지점을 순서대로 보여 줍니다.

실제 Claude Code 를 실행하지 않고, 문서의 이벤트 순서를 작은 시뮬레이터로 옮겼습니다.
각 단계에서 '이 훅이 거부하면 무슨 일이 생기는가'를 함께 출력합니다.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Event:
    name: str
    when: str
    can_block: bool
    note: str


EVENTS = [
    Event("SessionStart", "세션 시작·재개·압축 후", False, "추가 컨텍스트를 넣을 수 있음"),
    Event("UserPromptSubmit", "프롬프트 제출 직후", True, "프롬프트를 막거나 컨텍스트를 덧붙임"),
    Event("PreToolUse", "도구 실행 직전", True, "deny·ask·allow 로 호출을 막거나 확인"),
    Event("PermissionRequest", "권한 프롬프트 직전", True, "권한 판단을 대신할 수 있음"),
    Event("PostToolUse", "도구가 성공한 뒤", False, "결과를 검사하고 Claude 에게 피드백"),
    Event("PostToolUseFailure", "도구가 실패한 뒤", False, "실패 원인을 분석해 안내"),
    Event("Notification", "알림이 발생할 때", False, "데스크톱 알림·로그"),
    Event("Stop", "턴을 끝내려 할 때", True, "block 으로 계속하게 만듦"),
    Event("SessionEnd", "세션 종료", False, "정리·통계"),
]

print("도구 호출 한 번의 생애")
print("=" * 62)
for i, event in enumerate(EVENTS, 1):
    block = "차단 가능" if event.can_block else "지나감"
    print(f"{i}. {event.name:<20} {block:<6} {event.when}")
    print(f"   └ {event.note}")

print("\nPreToolUse 에서 거부하면?")
print("- 파일은 한 줄도 바뀌지 않습니다. 도구가 아직 실행되지 않았기 때문입니다.")
print("- stderr 또는 permissionDecisionReason 이 Claude 에게 전달됩니다.")
print("- 권한 규칙의 deny 와 함께 두면, 훅이 고장 나도 파일은 막힙니다.")

print("\nPostToolUse 에서 거부하면?")
print("- 파일은 이미 바뀌었습니다. 되돌리려면 git 이나 /rewind 가 필요합니다.")
print("- exit 2 의 stderr 는 Claude 에게 전달되어 다음 턴에서 고칠 단서가 됩니다.")
print("- 그래서 PostToolUse 는 '막는' 훅이 아니라 '고치게 하는' 훅입니다.")

print("\nStop 훅에서 계속하게 만들면?")
print("- Claude 는 reason 을 읽고 작업을 이어갑니다.")
print("- stop_hook_active 가 true 인데 또 block 하면 무한 루프가 됩니다.")
