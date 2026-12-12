"""실습: 분류 풀링과 NER 정렬·평가 (TODO를 채우세요)

구현할 함수
1. mean_pool(hidden, mask) -> (B, D)
   - hidden: (B, T, D), mask: (B, T) 0/1.
   - 패딩을 제외한 토큰의 평균. 실제 토큰이 없으면 0 벡터.
2. bio_to_spans(tags, ignore_index=-100) -> list[(start, end, type)]
   - B-XXX 로 시작, 같은 타입의 I-XXX 가 이어지면 같은 스팬.
   - O, ignore_index, 타입이 다른 I- 는 스팬을 닫습니다.
3. align_labels(word_ids, word_labels, ignore_index=-100) -> list[int]
   - word_ids[i] 가 None 이면 ignore_index.
   - 같은 단어의 첫 서브워드에만 word_labels[wid], 연속 서브워드는 ignore_index.
4. entity_f1(gold, pred) -> (precision, recall, f1)
   - gold/pred 는 (start, end, type) 튜플의 리스트.
   - 정확히 같은 스팬만 true positive.
"""

import torch


def mean_pool(hidden, mask):
    m = mask.unsqueeze(-1).to(hidden.dtype)
    return (hidden * m).sum(dim=1) / m.sum(dim=1).clamp(min=1e-9)


def bio_to_spans(tags, ignore_index=-100):
    spans, start, cur = [], None, None
    for i, tag in enumerate(tags):
        if tag == ignore_index or tag == "O":
            if cur is not None:
                spans.append((start, i - 1, cur))
                start, cur = None, None
            continue
        if tag.startswith("B-"):
            if cur is not None:
                spans.append((start, i - 1, cur))
            start, cur = i, tag[2:]
        elif tag.startswith("I-") and cur == tag[2:]:
            continue
        else:
            if cur is not None:
                spans.append((start, i - 1, cur))
            start, cur = None, None
    if cur is not None:
        spans.append((start, len(tags) - 1, cur))
    return spans


def align_labels(word_ids, word_labels, ignore_index=-100):
    labels, prev = [], None
    for wid in word_ids:
        if wid is None:
            labels.append(ignore_index)
        elif wid != prev:
            labels.append(word_labels[wid])
        else:
            labels.append(ignore_index)
        prev = wid
    return labels


def entity_f1(gold, pred):
    gold, pred = list(gold), list(pred)
    tp = len(set(gold) & set(pred))
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


if __name__ == "__main__":
    h = torch.tensor([[[1.0, 1.0], [3.0, 3.0], [9.0, 9.0]]])
    m = torch.tensor([[1, 1, 0]])
    print("mean_pool:", mean_pool(h, m))
    print("spans:", bio_to_spans(["B-PER", "I-PER", "O", "B-TASK"]))
    print("align:", align_labels([None, 0, 0, 1, None], ["B-PER", "O"]))

# ------------------------------------------------------------------ 자가 채점
_h = torch.tensor([[[1.0, 3.0], [3.0, 5.0], [100.0, 100.0]]])
_m = torch.tensor([[1, 1, 0]])
assert torch.allclose(mean_pool(_h, _m), torch.tensor([[2.0, 4.0]])), \
    "mean_pool: 패딩을 제외한 평균을 구하세요"
_m2 = torch.tensor([[1, 0, 0]])
assert torch.allclose(mean_pool(_h, _m2), torch.tensor([[1.0, 3.0]])), \
    "mean_pool: 유효 토큰이 하나면 그 값"
_m3 = torch.tensor([[0, 0, 0]])
assert torch.allclose(mean_pool(_h, _m3), torch.zeros(1, 2)), \
    "mean_pool: 유효 토큰이 없으면 0 벡터"
assert mean_pool(_h, _m).shape == (1, 2), "mean_pool: (B, D) 모양"

_t = ["B-PER", "I-PER", "O", "B-TASK", "I-TASK", "O", "B-ORG"]
assert bio_to_spans(_t) == [(0, 1, "PER"), (3, 4, "TASK"), (6, 6, "ORG")], \
    "bio_to_spans: B/I/O 를 스팬으로 복원하세요"
assert bio_to_spans(["O", "I-PER", "B-PER", "I-PER"]) == [(2, 3, "PER")], \
    "bio_to_spans: B 없이 시작하는 I 는 무시하고, 뒤의 정상 스팬은 잡아야 합니다"
assert bio_to_spans(["B-PER", "I-ORG", "O"]) == [(0, 0, "PER")], \
    "bio_to_spans: 타입이 다른 I 는 이전 스팬을 닫습니다"
assert bio_to_spans(["B-PER", -100, "I-PER"]) == [(0, 0, "PER")], \
    "bio_to_spans: ignore_index 는 스팬을 닫습니다"
assert bio_to_spans([]) == [], "bio_to_spans: 빈 입력은 빈 리스트"

_wids = [None, 0, 1, 1, 1, 2, None]
_wlab = ["B-PER", "B-TASK", "O"]
_al = align_labels(_wids, _wlab)
assert _al == [-100, "B-PER", "B-TASK", -100, -100, "O", -100], \
    f"align_labels: 첫 서브워드에만 라벨을 주세요. 현재 {_al}"
assert align_labels([None, None], []) == [-100, -100], "align_labels: 특수 토큰만 있으면 모두 -100"
assert len(align_labels(_wids, _wlab)) == len(_wids), "align_labels: 입력과 같은 길이"

_g = [(0, 1, "PER"), (3, 4, "TASK")]
assert entity_f1(_g, _g) == (1.0, 1.0, 1.0), "entity_f1: 완전 일치는 P=R=F1=1"
_p, _r, _f = entity_f1(_g, [(0, 1, "PER"), (3, 3, "TASK")])
assert abs(_p - 0.5) < 1e-9 and abs(_r - 0.5) < 1e-9 and abs(_f - 0.5) < 1e-9, \
    "entity_f1: 경계가 다르면 정답이 아닙니다"
_p2, _r2, _f2 = entity_f1(_g, [(0, 1, "PER")])
assert abs(_p2 - 1.0) < 1e-9 and abs(_r2 - 0.5) < 1e-9, "entity_f1: 미탐은 recall 을 낮춥니다"
assert entity_f1([], []) == (0.0, 0.0, 0.0), "entity_f1: 정답과 예측이 모두 비면 0"
assert entity_f1([], [(0, 0, "PER")]) == (0.0, 0.0, 0.0), "entity_f1: gold 가 비면 recall 0"

print("✅ 모든 테스트 통과!")
