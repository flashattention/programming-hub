"""예제 2: SLO 오류 예산과 번 레이트(burn rate)를 계산합니다.

- SLO 99.9% 라면 허용 오류율은 0.1% 입니다.
- 번 레이트가 1이면 예산을 정확히 30일 동안 다 쓰는 속도입니다.
- 짧은 창(1시간)과 긴 창(6시간)을 함께 봐서 거짓 경보를 줄입니다.

실행: python examples/02_slo_burn.py
"""

from __future__ import annotations

SLO = 0.999
WINDOW_DAYS = 30
WINDOWS = {
    "1h": {"minutes": 60, "requests": 12_000, "errors": 240},
    "6h": {"minutes": 360, "requests": 72_000, "errors": 1_080},
    "30d": {"minutes": WINDOW_DAYS * 24 * 60, "requests": 1_000_000, "errors": 1_500},
}


def burn_rate(slo: float, errors: int, total: int) -> float:
    if total <= 0:
        return 0.0
    allowed = 1 - slo
    return (errors / total) / allowed


def budget_remaining(slo: float, errors: int, total: int) -> float:
    """1.0 이면 예산 전부 남음, 0 이면 소진, 음수면 초과 사용."""
    allowed_errors = total * (1 - slo)
    if allowed_errors <= 0:
        return 0.0
    return 1 - (errors / allowed_errors)


print(f"SLO {SLO * 100:g}%, 허용 오류율 {(1 - SLO) * 100:g}%, 기간 {WINDOW_DAYS}일")
print(f"{'창':6} {'요청':>9} {'오류':>7} {'관측 오류율':>10} {'번 레이트':>10}")
for name, w in WINDOWS.items():
    rate = w["errors"] / w["requests"]
    burn = burn_rate(SLO, w["errors"], w["requests"])
    print(f"{name:6} {w['requests']:9,d} {w['errors']:7,d} {rate:10.3%} {burn:10.2f}")

burn_1h = burn_rate(SLO, WINDOWS["1h"]["errors"], WINDOWS["1h"]["requests"])
burn_6h = burn_rate(SLO, WINDOWS["6h"]["errors"], WINDOWS["6h"]["requests"])

print("\n=== 다중 창 경보 판정 ===")
print(f"- 1h 번 레이트 {burn_1h:.2f}, 6h 번 레이트 {burn_6h:.2f}")
if burn_1h >= 14.4 and burn_6h >= 6:
    level = "PAGE (즉시 대응)"
elif burn_6h >= 1:
    level = "TICKET (업무 시간 대응)"
else:
    level = "OK"
print(f"- 판정: {level}")
print("- 임계값 14.4/6 은 예시입니다. 팀의 SLO 와 대응 역량에 맞게 정합니다.")

remaining_30d = budget_remaining(SLO, WINDOWS["30d"]["errors"], WINDOWS["30d"]["requests"])
print("\n=== 30일 오류 예산 ===")
print(f"- 허용 오류 {WINDOWS['30d']['requests'] * (1 - SLO):,.0f}건 중 {WINDOWS['30d']['errors']:,}건 사용")
print(f"- 남은 예산 비율: {remaining_30d:.1%}")
if remaining_30d <= 0:
    print("- 이미 예산을 초과했습니다. 배포를 멈추고 안정화를 우선하는 정책이 필요합니다.")
elif burn_6h > 0:
    hours_left = remaining_30d * WINDOW_DAYS * 24 / burn_6h
    print(f"- 현재 6h 번 레이트가 계속되면 약 {hours_left:.1f}시간 뒤 예산 소진")

print("\n번 레이트 = 관측 오류율 / (1 - SLO)")
print("평균만 보면 짧은 폭발을 놓칩니다. 짧은 창과 긴 창을 함께 봅니다.")
