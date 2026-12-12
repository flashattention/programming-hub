"""리팩터링 전의 안전망: 특성화 테스트(characterization test).

테스트가 없는 레거시 코드를 고치기 전에, '지금 동작'을 그대로 기록해 두고
리팩터링한 코드가 같은 입력에 같은 출력을 내는지 비교합니다.
Claude 에게 큰 리팩터링을 맡길 때 첫 단계로 시키기 좋은 일입니다.
"""

import itertools


def shipping_fee_legacy(total, region, is_member):
    # 읽기 어려운 레거시 코드. 무엇이 '의도'이고 무엇이 '우연'인지 알 수 없다.
    if region == "JEJU":
        if total >= 50000:
            if is_member:
                return 0
            else:
                return 3000
        else:
            if is_member:
                return 3000
            else:
                return 6000
    else:
        if total >= 50000:
            return 0
        else:
            if is_member:
                return 0
            else:
                return 3000


def shipping_fee_refactored(total: int, region: str, is_member: bool) -> int:
    base = 0 if total >= 50_000 else 3_000
    surcharge = 3_000 if region == "JEJU" else 0
    fee = base + surcharge
    if is_member:
        fee = max(fee - 3_000, 0)
    return fee


# 1) 경계값을 포함한 입력 조합을 만든다
totals = [0, 49_999, 50_000, 50_001, 120_000]
regions = ["SEOUL", "JEJU"]
members = [True, False]
inputs = list(itertools.product(totals, regions, members))

# 2) 레거시의 현재 출력을 '정답'으로 기록한다 (옳은지는 묻지 않는다. 지금 동작을 고정할 뿐)
snapshot = {args: shipping_fee_legacy(*args) for args in inputs}
print(f"기록한 사례 {len(snapshot)}개. 예: {list(snapshot.items())[:3]}")

# 3) 리팩터링한 구현을 같은 입력으로 비교한다
diffs = [(args, want, shipping_fee_refactored(*args)) for args, want in snapshot.items() if shipping_fee_refactored(*args) != want]
for args, want, got in diffs:
    print(f"  동작이 달라짐: {args} → 기존 {want}, 리팩터링 후 {got}")

assert not diffs, "리팩터링이 기존 동작을 바꿨습니다"
print("리팩터링 후에도 20개 사례의 출력이 모두 같습니다. 이제 구조를 바꿔도 동작이 유지된다는 근거가 생겼습니다.")
