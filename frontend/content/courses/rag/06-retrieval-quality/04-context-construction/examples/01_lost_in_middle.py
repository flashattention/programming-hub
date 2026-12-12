"""lost in the middle — 위치별 사용률 가정으로 배치 전략을 비교한다.

실제 모델의 편향은 다르다. 여기서는 '앞과 끝은 잘 읽고 중간은 덜 읽는다'는
단순 모델로 순서 전략의 효과를 보여 준다.
"""

N = 7


def used(position, n=N):
    """중간 구간(2 ~ n-3)은 읽지 않는다고 가정."""
    return not (2 <= position <= n - 3)


def arrange_rank_order(ids):
    return list(ids)


def arrange_edges(ids):
    if len(ids) <= 2:
        return list(ids)
    return [ids[0]] + list(ids[2:]) + [ids[1]]


ranked = [f"근거{i}" for i in range(1, N + 1)]
for name, arrangement in (("관련도 순", arrange_rank_order(ranked)), ("앞뒤 분산", arrange_edges(ranked))):
    print(f"\n[{name}]")
    for position, doc in enumerate(arrangement):
        mark = "사용" if used(position) else "무시"
        print(f"  위치 {position}: {doc:<5} → {mark}")
    top3 = ranked[:3]
    hit = sum(1 for doc in top3 if used(arrangement.index(doc)))
    print(f"  상위 3개 근거 중 사용: {hit}/3")

print("""
[읽을 것]
 - 관련도 순으로만 두면 3~5위 근거가 중간에 묻힌다.
 - 앞뒤 분산은 1위를 앞, 2위를 끝에 두어 상위 근거가 중간을 피하게 한다.
 - 컨텍스트가 길수록 중간 구간이 넓어진다. 근거 수를 줄이는 것도 방법이다.
 - 이 모델은 설명용 가정이다. 실제 모델·프롬프트·길이에서 직접 측정해야 한다.
 - 하위 질문이 여러 개면 질문별 대표 근거를 앞에 두는 방식도 고려한다.""")
