"""파이프라인 계약: 입력 파일 · 출력 파일 · 종료 코드 · 실행 로그.

claude 를 부르지 않고, 같은 계약을 가짜 실행으로 재현한다.
실무 스크립트에서 이 네 가지를 한 묶음으로 남기는 습관이 중요하다.
"""

import hashlib
import json
import tempfile
from pathlib import Path

PROMPT = "staged diff 에서 버그 가능성만 보고해 줘"


def run_fake(input_text: str, out_dir: Path) -> int:
    """실제 claude -p 호출을 대신하는 가짜 실행. 입력과 출력을 파일로 남긴다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    input_path = out_dir / "input.diff"
    input_path.write_text(input_text, encoding="utf-8")

    payload = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "src/cart.py:88 — 할인 적용 뒤 합계를 다시 계산하지 않습니다.",
        "session_id": "sess_demo_1",
        "total_cost_usd": 0.008,
        "usage": {"input_tokens": 920, "output_tokens": 64},
    }
    (out_dir / "result.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    digest = hashlib.sha256(input_text.encode()).hexdigest()[:12]
    log_line = f"exit=0 session={payload['session_id']} cost={payload['total_cost_usd']} input_sha={digest}\n"
    (out_dir / "run.log").write_text(log_line, encoding="utf-8")
    return 0


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "runs" / "2026-12-13-review"
    diff = "--- a/src/cart.py\n+++ b/src/cart.py\n- total = subtotal\n+ total = subtotal - discount\n"
    code = run_fake(diff, out)

    print("종료 코드:", code)
    print("남은 파일:", sorted(p.name for p in out.iterdir()))
    print()
    print("run.log:")
    print((out / "run.log").read_text(encoding="utf-8").strip())
    print()
    result = json.loads((out / "result.json").read_text(encoding="utf-8"))
    print("다음 단계가 읽을 필드:")
    print("  ok       :", result["type"] == "result" and not result["is_error"])
    print("  text     :", result["result"])
    print("  cost_usd :", result["total_cost_usd"])
    print()
    print("입력 해시를 남기면 이 리뷰가 어떤 코드에 대한 것인지 재구성할 수 있습니다.")
