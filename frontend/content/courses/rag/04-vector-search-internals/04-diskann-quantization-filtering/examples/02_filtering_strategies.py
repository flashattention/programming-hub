"""필터 전략 — 선택도에 따라 사후·오버샘플·사전 필터가 어떻게 달라지는가.

테넌트 크기를 50%·10%·1%로 만들고, 각 테넌트에 대해
 - 사후 필터: 전체 top-10 → 필터
 - 오버샘플: 전체 top-100 → 필터 → top-10
 - 사전 필터: 테넌트 문서만 정확 검색
의 결과 수와 recall@10을 비교한다.
"""

import numpy as np

rng = np.random.default_rng(6)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


n, d = 2000, 16
centers = normalize(rng.normal(size=(40, d)))
X = normalize(centers[rng.integers(0, 40, size=n)] + 0.35 * rng.normal(size=(n, d)))
queries = normalize(centers[rng.integers(0, 40, size=40)] + 0.35 * rng.normal(size=(40, d)))

# 테넌트 크기: big 50%, mid 10%, small 1%
tenant = np.array(["big"] * 1000 + ["mid"] * 200 + ["small"] * 20 + ["other"] * (n - 1220))
groups = {"big": tenant == "big", "mid": tenant == "mid", "small": tenant == "small"}

print("[1] 테넌트별 선택도")
for name, mask in groups.items():
    print(f"    {name:<6} {mask.sum():>5}개  {mask.mean():.1%}")


def filtered_truth(q, mask, k=10):
    idx = np.where(mask)[0]
    return set(idx[np.argsort(-(X[idx] @ q))[:k]])


def evaluate(strategy, mask, k=10):
    recalls, counts = [], []
    for q in queries:
        truth = filtered_truth(q, mask, k)
        if strategy == "post":
            top = np.argsort(-(X @ q))[:10]
            got = [i for i in top if mask[i]][:k]
        elif strategy == "over":
            top = np.argsort(-(X @ q))[:100]
            got = [i for i in top if mask[i]][:k]
        else:  # pre
            idx = np.where(mask)[0]
            got = idx[np.argsort(-(X[idx] @ q))[:k]]
        counts.append(len(got))
        recalls.append(len(set(got) & truth) / k)
    return float(np.mean(recalls)), float(np.mean(counts))


print("\n[2] 전략별 recall@10 / 평균 결과 수")
print("    tenant  선택도   사후필터        오버샘플100      사전필터")
for name, mask in groups.items():
    post = evaluate("post", mask)
    over = evaluate("over", mask)
    pre = evaluate("pre", mask)
    print(f"    {name:<6}  {mask.mean():>6.1%}  {post[0]:.2f}/{post[1]:>4.1f}  {over[0]:.2f}/{over[1]:>4.1f}  {pre[0]:.2f}/{pre[1]:>4.1f}")

print("""
[3] 읽을 것
 - 선택도가 높으면 사후 필터도 k를 채운다. 선택도가 낮으면 결과가 비고 recall이 0에 가깝다.
 - 오버샘플은 중간 선택도에서 효과가 있지만, 1%에서는 100개를 뽑아도 1개 남짓이다.
 - 사전 필터는 recall 1.0이지만 후보가 적으면 ANN 이점이 사라진다. 작은 테넌트는 브루트포스가 낫다.
 - 실제 시스템은 테넌트 파티션·필터 가능한 그래프·동적 오버샘플을 조합한다.
 - 결과가 k보다 적을 때 다른 테넌트 문서로 채우면 보안 사고다.""")
