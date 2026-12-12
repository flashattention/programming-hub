"""과제: 작업 성격을 분류하고 알맞은 실행 모델을 고르세요.

배경
- 동시성 도구를 고르려면 먼저 작업이 I/O 바운드인지 CPU 바운드인지 알아야 합니다.

구현할 것
1) Job.kind 프로퍼티
   - io_seconds > 0 이고 cpu_units == 0  -> "io"
   - io_seconds == 0 이고 cpu_units > 0  -> "cpu"
   - 둘 다 > 0                            -> "mixed"
   - 둘 다 0                              -> ValueError
2) recommend(kind) -> str
   - "io"    -> "thread"
   - "cpu"   -> "process"
   - "mixed" -> "hybrid"
   - 그 밖의 값 -> ValueError
3) run_io_jobs(jobs, workers=4) -> dict[str, str]
   - 모든 job 이 kind == "io" 인지 확인하고 아니면 ValueError
   - workers 가 1 미만이면 ValueError
   - ThreadPoolExecutor 로 각 job 을 동시에 실행 (time.sleep(job.io_seconds))
   - {name: f"{name}:done"} 를 입력 순서대로 담아 반환
   - 빈 목록이면 빈 dict
4) total_cpu_units(jobs) -> int
   - 모든 job 의 cpu_units 합계

실행: python exercise.py
정답: solution.py
"""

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
        # TODO: io / cpu / mixed 를 구분하고, 둘 다 0 이면 ValueError 를 던지세요.
        return "unknown"


def recommend(kind: str) -> str:
    # TODO: RECOMMENDATIONS 에서 찾고, 없으면 ValueError 를 던지세요.
    return "unknown"


def _run_one(job: Job) -> tuple[str, str]:
    time.sleep(job.io_seconds)
    return job.name, f"{job.name}:done"


def run_io_jobs(jobs: list[Job], workers: int = 4) -> dict[str, str]:
    # TODO: 검증 후 ThreadPoolExecutor 로 실행하고 결과를 dict 로 반환하세요.
    return {}


def total_cpu_units(jobs: list[Job]) -> int:
    # TODO: cpu_units 합계를 반환하세요.
    return 0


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
