"""작업별로 어떤 표면(CLI·IDE·브라우저·데스크톱)을 쓸지 정리합니다.

정답을 강제하는 표가 아니라, 판단 기준을 눈에 보이게 만드는 예시입니다.
"""

from __future__ import annotations

from dataclasses import dataclass

SURFACES = {
    "cli": "파일·셸·테스트·자동화",
    "ide": "diff 검토·선택 컨텍스트·진단",
    "browser": "실제 페이지 클릭·입력·콘솔",
    "desktop": "API 없는 네이티브 앱",
}


@dataclass
class Task:
    name: str
    primary: str
    secondary: str
    reason: str


TASKS = [
    Task("주문 API에 커서 페이지네이션 추가", "cli", "ide", "코드·테스트가 중심, diff 는 IDE 에서 검토"),
    Task("타입 오류 12개 정리", "ide", "cli", "진단과 diff 를 보며 파일별 수정"),
    Task("환불 버튼의 비활성 상태 확인", "browser", "ide", "실제 화면과 콘솔을 봐야 함"),
    Task("레거시 사내 앱에서 재현", "desktop", "cli", "API·브라우저 자동화가 없음"),
    Task("PR 전 전체 테스트", "cli", "ide", "종료 코드와 로그가 판단 근거"),
    Task("모바일 화면에서 텍스트 잘림 확인", "browser", "ide", "뷰포트를 바꿔 실제 렌더링 확인"),
]

print(f"{'작업':<34} {'주 표면':<8} {'보조':<8} 이유")
print("-" * 96)
for task in TASKS:
    print(f"{task.name:<34} {task.primary:<8} {task.secondary:<8} {task.reason}")

print("\n표면 설명")
for key, desc in SURFACES.items():
    print(f"- {key:<8} {desc}")

print("\n판단 순서:")
print("1. 코드·테스트로 확인할 수 있나? → CLI")
print("2. diff·진단·선택 범위가 중요하나? → IDE 추가")
print("3. 실제 화면·콘솔이 필요하나? → 브라우저")
print("4. 브라우저로 접근할 수 없는 앱인가? → 데스크톱 computer use")
