"""MTEB 표 읽기 — 전체 평균, Retrieval 평균, 한국어 평균은 다른 순위를 만든다.

아래 숫자는 설명을 위한 가상의 값이다. 실제 리더보드 값이 아니다.
"""

models = [
    {"name": "A-general", "retrieval": 52.0, "classification": 78.0, "clustering": 55.0, "sts": 84.0, "ko_retrieval": 48.0},
    {"name": "B-retrieval", "retrieval": 58.0, "classification": 70.0, "clustering": 48.0, "sts": 76.0, "ko_retrieval": 54.0},
    {"name": "C-korean", "retrieval": 55.0, "classification": 72.0, "clustering": 51.0, "sts": 78.0, "ko_retrieval": 61.0},
    {"name": "D-large", "retrieval": 60.0, "classification": 80.0, "clustering": 57.0, "sts": 86.0, "ko_retrieval": 52.0},
]


def mean(values):
    return sum(values) / len(values)


def rank(title, key):
    print(f"\n[{title}]")
    ordered = sorted(models, key=lambda m: -m[key])
    for i, m in enumerate(ordered, 1):
        print(f"    {i}. {m['name']:<12} {m[key]:.1f}")


for m in models:
    m["overall"] = mean([m["retrieval"], m["classification"], m["clustering"], m["sts"]])

rank("전체 평균 (4개 과제 단순 평균)", "overall")
rank("Retrieval만", "retrieval")
rank("한국어 Retrieval만", "ko_retrieval")

print("""
[4] 읽을 것
 - 전체 평균 1위(D-large)가 Retrieval에서는 1위, 한국어 Retrieval에서는 3위다.
 - 분류·군집·STS가 강한 모델이 RAG에 최적이라는 보장은 없다.
 - 리더보드에서 언어 필터와 Retrieval 열을 먼저 보고, 우리 도메인 골든셋으로 다시 검증한다.
 - 평균 방식(단순 평균·가중 평균·과제별 평균)이 순위를 바꾼다. 표의 산식을 확인한다.""")

print("\n[5] 가중 평균을 바꾸면 순위가 또 바뀐다")
weights = {"retrieval": 0.7, "classification": 0.1, "clustering": 0.1, "sts": 0.1}
for m in models:
    m["weighted"] = sum(m[k] * w for k, w in weights.items())
rank("Retrieval 가중 70%", "weighted")
print("    → RAG에는 Retrieval 가중치를 높인 평균이 더 현실적이다. 그래도 최종은 도메인 평가다.")
