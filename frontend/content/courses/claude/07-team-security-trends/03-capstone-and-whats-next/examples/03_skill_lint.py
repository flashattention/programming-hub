"""SKILL.md 프런트매터를 검사하는 작은 린터."""

import yaml

sample = """---
name: release-check
description: 릴리스 전에 테스트·타입·변경 범위를 점검하고 보고서를 만든다. "릴리스 점검" 요청에 사용한다.
allowed-tools: Read, Bash(pnpm test *)
---

1. 변경 범위를 확인한다.
2. 타입 검사를 실행한다.
3. 테스트를 실행한다.
4. 실패하면 멈춘다.
5. 결과를 보고한다.
"""

parts = sample.split("---", 2)
meta = yaml.safe_load(parts[1]) or {}
body = parts[2].strip()

issues = []
if meta.get("name") != "release-check":
    issues.append("name 은 release-check 여야 합니다")
description = str(meta.get("description", ""))
if len(description) < 30:
    issues.append("description 이 너무 짧습니다")
if "릴리스" not in description:
    issues.append("description 에 '릴리스'가 없습니다")
if "Read" not in str(meta.get("allowed-tools", "")):
    issues.append("allowed-tools 에 Read 가 없습니다")
steps = sum(1 for line in body.splitlines() if line[:1].isdigit() and "." in line[:3])
if steps < 5:
    issues.append(f"번호 단계가 5개 미만입니다 ({steps})")

print("프런트매터:", {key: meta[key] for key in meta})
print("본문 단계 수:", steps)
print("검사 결과:", "문제 없음" if not issues else issues)
print()
print("description 은 모델이 스킬을 고르는 유일한 단서다.")
print("'무엇을 한다'보다 '어떤 요청에서 쓴다'를 함께 적는다.")
