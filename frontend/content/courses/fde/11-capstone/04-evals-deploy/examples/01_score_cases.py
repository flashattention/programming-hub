"""예제 1: 골든셋으로 에이전트 출력을 코드 채점하고 릴리스 게이트를 봅니다.

녹화된 에이전트 출력(data/agent_outputs.jsonl)을 골든셋과 비교합니다.
모델을 다시 호출하지 않으므로 빠르고 결정적이며, 회귀 테스트에 적합합니다.

실행: python examples/01_score_cases.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solution


def main() -> None:
    results, summary = solution.evaluate()
    released, reasons = solution.release_gate(summary)
    print("== 코드 기반 평가 ==")
    solution.render(results, summary, released, reasons)
    print("\n실패한 케이스는 데이터가 아니라 '어떤 약속을 못 지켰는지'로 읽습니다.")
    print("예: G-002 인용 누락 → 검색은 했지만 답변에 출처를 붙이지 않음")


if __name__ == "__main__":
    main()
