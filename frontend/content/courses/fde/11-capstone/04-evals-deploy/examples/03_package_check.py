"""예제 3: 배포 패키지(Dockerfile·매니페스트·런북)를 배포 전에 검사합니다.

Docker 가 없는 환경에서도 텍스트만으로 확인할 수 있는 항목을 자동 검사합니다.
실제 배포 전에는 이미지 스캔·서명·취약점 검사도 함께 수행해야 합니다.

실행: python examples/03_package_check.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DEPLOY = BASE / "deploy"


def check(name: str, ok: bool, detail: str) -> tuple[str, bool, str]:
    return name, ok, detail


def main() -> None:
    dockerfile = (DEPLOY / "Dockerfile").read_text(encoding="utf-8")
    runbook = (DEPLOY / "runbook.md").read_text(encoding="utf-8")
    checklist = (DEPLOY / "release_checklist.md").read_text(encoding="utf-8")
    requirements = (DEPLOY / "requirements.txt").read_text(encoding="utf-8")
    manifest = json.loads((DEPLOY / "manifest.json").read_text(encoding="utf-8"))

    from_line = next(line for line in dockerfile.splitlines() if line.startswith("FROM "))
    checks = [
        check("베이스 이미지 버전 고정", "latest" not in from_line and ":" in from_line, from_line),
        check("비루트 사용자", bool(re.search(r"^USER (?!root)", dockerfile, re.M)), "USER 지시어"),
        check("헬스체크", "HEALTHCHECK" in dockerfile, "HEALTHCHECK"),
        check("비밀 값 없음", not re.search(r"(API_KEY|SECRET|sk-[A-Za-z0-9])", dockerfile), "Dockerfile"),
        check("의존성 고정", all(line.startswith("#") or "==" in line for line in requirements.splitlines() if line.strip()), "requirements.txt"),
        check("매니페스트 버전", manifest.get("version") not in (None, "", "0.0.0"), str(manifest.get("version"))),
        check("SLO 정의", "slo" in manifest and "p95_latency_ms" in manifest["slo"], "manifest.slo"),
        check("런북 롤백 절", "## 3. 롤백" in runbook, "runbook.md"),
        check("런북 모니터링 절", "## 4. 모니터링" in runbook, "runbook.md"),
        check("런북 연락처 절", "## 8. 연락처" in runbook, "runbook.md"),
        check("알려진 제한 문서화", "알려진 제한" in runbook, "runbook.md"),
        check("릴리스 체크리스트", checklist.count("- [ ]") >= 8, f"{checklist.count('- [ ]')}개 항목"),
    ]

    print("== 배포 패키지 사전 점검 ==")
    for name, ok, detail in checks:
        print(f"{'✅' if ok else '❌'} {name}: {detail}")
    failed = [name for name, ok, _ in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} 통과")
    if failed:
        print(f"보완 필요: {', '.join(failed)}")
    else:
        print("패키지 기본 점검을 통과했습니다. 이미지 빌드·스캔·서명은 별도 단계입니다.")


if __name__ == "__main__":
    main()
