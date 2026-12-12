"""예제 3: 인시던트 데이터로 고객 상태 공유 초안을 만듭니다.

- 현재 상태(조사 중/완화/복구)를 타임스탬프로 판단합니다.
- 사실과 추정을 구분하고, 다음 업데이트 시각을 명시합니다.
- 내부 시스템 이름·다른 고객 정보·개인정보는 넣지 않습니다.

실행: python examples/03_customer_update.py
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

INCIDENT = Path("data/incident.json")
NEXT_UPDATE_MIN = 30


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


data = json.loads(INCIDENT.read_text(encoding="utf-8"))
updates = [e for e in data["events"] if e["type"] == "customer_update"]
last_update = parse_ts(updates[-1]["at"]) if updates else parse_ts(data["started_at"])
next_update = last_update + timedelta(minutes=NEXT_UPDATE_MIN)

if data.get("resolved_at"):
    status = "복구 완료"
    detail = "서비스가 정상 상태이며, 현재 모니터링을 유지하고 있습니다."
elif data.get("mitigated_at"):
    status = "완화됨"
    detail = "영향이 줄었으며, 정상화 여부를 확인하고 있습니다."
else:
    status = "조사 중"
    detail = "영향 범위와 원인을 확인하고 있습니다."

impact = data["impact"]
display_name = data.get("display_name", "서비스")
lines = [
    f"[{data['customer']}] {display_name} 장애 상태 공유 ({data['id']})",
    "",
    f"- 현재 상태: {status}",
    f"- 영향: {data.get('customer_impact', '일부 기능이 지연될 수 있습니다.')}",
    f"- 영향 규모(확인된 범위): 실패 요청 {impact['requests_failed']:,}건, 지연 주문 {impact['orders_delayed']:,}건",
    f"- 조치: {detail}",
    f"- 원인: 확인된 사실만 공유하며, 추정은 확정 후 안내드립니다.",
    f"- 다음 업데이트: {next_update.strftime('%Y-%m-%d %H:%M')} UTC",
    "",
    "문의는 담당 채널로 부탁드립니다. 불편을 드려 죄송합니다.",
]

print("=== 고객 공유 초안 ===")
print("\n".join(lines))
print("\n=== 발송 전 점검 ===")
print("- 개인정보·다른 고객 정보가 없는가")
print("- 확인되지 않은 원인을 단정하지 않았는가")
print("- 다음 업데이트 시각이 실제로 지킬 수 있는 시간인가")
print("- 내부 시스템 이름·보안 정보가 노출되지 않았는가")
