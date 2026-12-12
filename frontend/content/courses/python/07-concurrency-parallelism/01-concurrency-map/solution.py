"""정답: 작업 성격 분류와 실행 모델 선택"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

RECOMMENDATIONS = {
    "io": "thread",
    "cpu": "process",
    "mixed": "hybrid",
}


@dataclass(frozen=True)
class Job:
    name: str
    io_seconds: float = 0.0
    cpu_units: int = 0

    @property
    def kind(self) -> str:
        has_io = self.io_seconds > 0
        has_cpu = self.cpu_units > 0
        if has_io and has_cpu:
            return "mixed"
        if has_io:
            return "io"
        if has_cpu:
            return "cpu"
        raise ValueError(f"{self.name}: io_seconds 와 cpu_units 가 모두 0 입니다")


def recommend(kind: str) -> str:
    try:
        return RECOMMENDATIONS[kind]
    except KeyError:
        raise ValueError(f"알 수 없는 작업 종류: {kind}") from None


def _run_one(job: Job) -> tuple[str, str]:
    time.sleep(job.io_seconds)
    return job.name, f"{job.name}:done"


def run_io_jobs(jobs: list[Job], workers: int = 4) -> dict[str, str]:
    if workers <= 0:
        raise ValueError("workers 는 1 이상이어야 합니다")
    for job in jobs:
        if job.kind != "io":
            raise ValueError(f"{job.name}: run_io_jobs 는 I/O 작업만 받습니다")
    if not jobs:
        return {}
    with ThreadPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
        pairs = pool.map(_run_one, jobs)
        return dict(pairs)


def total_cpu_units(jobs: list[Job]) -> int:
    return sum(job.cpu_units for job in jobs)


# ---- 자가 채점 ----------------------------------------------------------
if __name__ == "__main__":
    try:
        assert Job("fetch", io_seconds=0.01).kind == "io", "io_seconds 만 있으면 io 입니다"
        assert Job("settle", cpu_units=100).kind == "cpu", "cpu_units 만 있으면 cpu 입니다"
        assert Job("report", io_seconds=0.01, cpu_units=10).kind == "mixed", "둘 다 있으면 mixed 입니다"

        try:
            Job("empty").kind
        except ValueError:
            pass
        else:
            raise AssertionError("io_seconds 와 cpu_units 가 모두 0 이면 ValueError 여야 합니다")

        assert recommend("io") == "thread"
        assert recommend("cpu") == "process"
        assert recommend("mixed") == "hybrid"
        try:
            recommend("gpu")
        except ValueError:
            pass
        else:
            raise AssertionError("알 수 없는 kind 는 ValueError 여야 합니다")

        jobs = [
            Job("fetch-1", io_seconds=0.005),
            Job("fetch-2", io_seconds=0.005),
            Job("fetch-3", io_seconds=0.005),
        ]
        result = run_io_jobs(jobs, workers=3)
        assert result == {
            "fetch-1": "fetch-1:done",
            "fetch-2": "fetch-2:done",
            "fetch-3": "fetch-3:done",
        }, f"결과가 예상과 다릅니다: {result}"
        assert list(result) == [job.name for job in jobs], "결과는 입력 순서를 유지해야 합니다"
        assert run_io_jobs([]) == {}, "빈 목록은 빈 dict 여야 합니다"

        try:
            run_io_jobs([Job("settle", cpu_units=10)])
        except ValueError:
            pass
        else:
            raise AssertionError("CPU 작업을 run_io_jobs 에 넘기면 ValueError 여야 합니다")

        try:
            run_io_jobs([], workers=0)
        except ValueError:
            pass
        else:
            raise AssertionError("workers 가 0 이면 ValueError 여야 합니다")

        mixed = [Job("a", io_seconds=0.1, cpu_units=7), Job("b", cpu_units=3)]
        assert total_cpu_units(mixed) == 10, "cpu_units 합계를 계산해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
