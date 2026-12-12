"""사람 승인(HITL) — 위험한 쓰기 작업을 승인 게이트 뒤에 둡니다.

환불은 금액이 작으면 자동, 크면 담당자 승인이 필요합니다.
승인 거부 시 실행하지 않고, 승인된 작업은 멱등 키로 중복 실행을 막습니다.
모든 시도는 감사 로그에 남깁니다.
"""

from __future__ import annotations

from dataclasses import dataclass, field

AUTO_LIMIT = 100_000


@dataclass
class AuditLog:
    entries: list[dict] = field(default_factory=list)

    def add(self, **event) -> None:
        self.entries.append(event)


class RefundService:
    def __init__(self) -> None:
        self.executed: list[dict] = []
        self.results: dict[str, dict] = {}
        self.audit = AuditLog()

    def refund(self, *, order_id: str, amount: int, idempotency_key: str, approver=None) -> dict:
        if idempotency_key in self.results:
            self.audit.add(event="duplicate", key=idempotency_key, order_id=order_id, amount=amount)
            return {**self.results[idempotency_key], "duplicate": True}

        if amount > AUTO_LIMIT:
            approved = bool(approver and approver({"order_id": order_id, "amount": amount}))
            self.audit.add(event="approval", key=idempotency_key, order_id=order_id, amount=amount, approved=approved)
            if not approved:
                return {"status": "denied", "reason": "승인되지 않았습니다"}
        else:
            self.audit.add(event="auto", key=idempotency_key, order_id=order_id, amount=amount)

        result = {"status": "refunded", "order_id": order_id, "amount": amount, "duplicate": False}
        self.executed.append(result)
        self.results[idempotency_key] = result
        return result


def manager_approves(request: dict) -> bool:
    print(f"  [승인 요청] {request}")
    return request["amount"] <= 500_000


service = RefundService()

print("1) 소액 환불 — 자동")
small = service.refund(order_id="HB-8001", amount=30_000, idempotency_key="rf-001")
print("  결과:", small)
assert small["status"] == "refunded" and len(service.executed) == 1

print("\n2) 고액 환불 — 승인 거부")
denied = service.refund(order_id="HB-8002", amount=900_000, idempotency_key="rf-002", approver=lambda req: False)
print("  결과:", denied)
assert denied["status"] == "denied" and len(service.executed) == 1, "거부된 환불은 실행되면 안 됩니다"

print("\n3) 고액 환불 — 승인")
approved = service.refund(order_id="HB-8003", amount=450_000, idempotency_key="rf-003", approver=manager_approves)
print("  결과:", approved)
assert approved["status"] == "refunded" and len(service.executed) == 2

print("\n4) 같은 멱등 키로 재시도")
retry = service.refund(order_id="HB-8003", amount=450_000, idempotency_key="rf-003", approver=manager_approves)
print("  결과:", retry)
assert retry["duplicate"] is True and len(service.executed) == 2, "같은 키는 중복 실행하지 않습니다"

print("\n감사 로그")
for entry in service.audit.entries:
    print(" ", entry)

assert [e["event"] for e in service.audit.entries] == ["auto", "approval", "approval", "duplicate"]
assert service.audit.entries[1]["approved"] is False
assert service.audit.entries[2]["approved"] is True

print("\n정리")
print("- 금액·권한 기준으로 자동/승인을 나누고, 거부되면 실행하지 않습니다.")
print("- 멱등 키로 재시도·중복 호출을 안전하게 만듭니다.")
print("- 승인 요청·결과·실행을 감사 로그에 남겨 나중에 추적할 수 있게 합니다.")
