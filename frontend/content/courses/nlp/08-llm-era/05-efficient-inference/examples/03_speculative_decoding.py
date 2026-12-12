"""Speculative decoding 시뮬레이션: 초안 모델이 제안하고 대상 모델이 검증한다.

초안 모델이 k개 토큰을 빠르게 생성하면, 대상 모델은 한 번의 순전파로
여러 토큰을 검증합니다. 수락된 접두사 길이에 따라 얻는 토큰 수가 달라집니다.
"""


def simulate(rounds):
    """rounds: [(drafted, accepted), ...]"""
    total_drafted = sum(d for d, _ in rounds)
    total_accepted = sum(a for _, a in rounds)
    target_calls = len(rounds)
    # 수락된 토큰 + 각 대상 호출에서 추가로 생성되는 1개
    produced = total_accepted + target_calls
    return {
        "drafted": total_drafted,
        "accepted": total_accepted,
        "target_calls": target_calls,
        "produced": produced,
        "acceptance_rate": total_accepted / total_drafted if total_drafted else 0.0,
        "tokens_per_target_call": produced / target_calls if target_calls else 0.0,
        "draft_efficiency": total_accepted / total_drafted if total_drafted else 0.0,
    }


scenarios = {
    "높은 수락률": [(4, 4), (4, 3), (4, 4), (4, 3)],
    "중간 수락률": [(4, 2), (4, 1), (4, 2), (4, 0)],
    "낮은 수락률": [(4, 0), (4, 1), (4, 0), (4, 0)],
}

print(f"{'시나리오':<12}{'수락률':>8}{'대상 호출':>10}{'생성 토큰':>10}{'호출당 토큰':>12}")
for name, rounds in scenarios.items():
    s = simulate(rounds)
    print(f"{name:<12}{s['acceptance_rate']:>8.2f}{s['target_calls']:>10}{s['produced']:>10}{s['tokens_per_target_call']:>12.2f}")

print()
print("해석:")
print("- 수락률이 높을수록 대상 모델 호출 한 번에 더 많은 토큰을 얻습니다.")
print("- 수락률이 낮으면 초안 생성 비용만 늘어나 손해입니다.")
print("- 초안 모델은 대상 모델과 분포가 비슷해야 수락률이 높습니다.")
print("- 실제 구현은 검증 확률·샘플링 방식에 따라 달라지며, 품질이 동일하지 않을 수 있습니다.")
print("- 초안 모델·대상 모델의 지연 비율도 함께 측정해야 실제 이득을 알 수 있습니다.")
