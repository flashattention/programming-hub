"""워크플로 종류별 최소 권한을 표로 확인한다.

GitHub Actions 의 permissions 는 job 이 GITHUB_TOKEN 으로 할 수 있는 일을 정한다.
리뷰 봇에게 저장소 쓰기 권한을 주지 않는 것이 이 표의 목적이다.
"""

jobs = {
    "PR 리뷰 (읽기 전용)": {
        "contents": "read",
        "pull-requests": "read",
        "issues": "read",
        "id-token": "write",
    },
    "PR 리뷰 + 코멘트 작성": {
        "contents": "read",
        "pull-requests": "write",
        "issues": "write",
        "id-token": "write",
    },
    "이슈 → PR (코드 수정)": {
        "contents": "write",
        "pull-requests": "write",
        "issues": "write",
        "id-token": "write",
    },
    "야간 리포트 (읽기 전용)": {
        "contents": "read",
        "issues": "read",
        "id-token": "write",
    },
}

print(f"{'작업':<24} | 권한")
print("-" * 72)
for name, perms in jobs.items():
    summary = ", ".join(f"{k}={v}" for k, v in perms.items())
    print(f"{name:<24} | {summary}")

print()
print("읽기 전용 리뷰에 contents: write 가 필요하지 않습니다.")
print("수정 job 은 별도 워크플로로 분리해 쓰기 권한과 비밀을 좁힙니다.")
print("id-token: write 는 Action 의 GitHub App 인증에 필요합니다.")
