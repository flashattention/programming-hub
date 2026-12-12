"""백그라운드 작업의 상태 전이를 작은 레지스트리로 흉내 냅니다.

핵심은 '끝났다는 알림을 받기 전에는 결과를 확정하지 않는다'는 규칙입니다.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Job:
    id: str
    label: str
    status: str = "running"
    output: list[str] = field(default_factory=list)
    exit_code: int | None = None

    def write(self, line: str) -> None:
        self.output.append(line)

    def finish(self, code: int) -> None:
        self.exit_code = code
        self.status = "done" if code == 0 else "failed"


class Registry:
    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}

    def start(self, job_id: str, label: str) -> Job:
        job = Job(job_id, label)
        self.jobs[job_id] = job
        print(f"start {job.id}: {job.label} → 제어가 즉시 돌아옵니다")
        return job

    def notify(self, job_id: str) -> None:
        job = self.jobs[job_id]
        print(f"notify {job.id}: status={job.status}, exit={job.exit_code}")
        print(f"  마지막 출력: {job.output[-1] if job.output else '(없음)'}")

    def summary(self) -> None:
        print("\n세션의 백그라운드 목록")
        for job in self.jobs.values():
            mark = {"running": "…", "done": "✅", "failed": "❌"}[job.status]
            print(f"  {mark} {job.id:<12} {job.status:<8} {job.label}")


registry = Registry()
tests = registry.start("bash-1", "pytest tests/orders")
build = registry.start("bash-2", "pnpm build")

tests.write("collected 82 items")
tests.write("78 passed, 4 failed")
tests.finish(1)

build.write("vite v7 building for production...")
build.write("✓ built in 12.4s")
build.finish(0)

print("\n중간에 상태를 물어보면:")
print("  running 인 작업은 '아직 결과 없음'입니다. 출력 일부만 보고 성공이라 단정하지 않습니다.")

registry.notify("bash-1")
registry.notify("bash-2")
registry.summary()

print("\n실무 규칙:")
print("- 백그라운드 작업의 출력은 파일에 쌓입니다. 완료 알림 뒤에 마지막 줄과 종료 코드를 확인합니다.")
print("- 테스트가 도는 동안 같은 파일을 편집하지 않습니다.")
print("- 실패한 작업은 원인을 읽고, 필요하면 포그라운드에서 다시 실행합니다.")
