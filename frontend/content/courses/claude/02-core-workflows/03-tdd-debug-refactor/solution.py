"""과제: 재현 테스트를 먼저 쓰고, 그다음에 고치기

고객 지원 티켓
  "주문 10,000원을 3개 상품으로 나눠 부분 환불 내역을 만들면 합계가 9,999원입니다. 1원이 사라집니다."

환불 금액을 상품 n개에 나누는 함수 split_refund_buggy 에 버그가 있습니다.
Claude 에게 시킬 때와 같은 순서로 직접 해 봅니다.

  1단계  test_reproduces_bug(split) 를 쓴다.
         - split 은 테스트할 구현(함수)입니다. split(total, n) 을 호출해 assert 로 검증하세요.
         - 버그가 있는 구현에서는 AssertionError 로 실패하고, 올바른 구현에서는 통과해야 합니다.
         - 티켓의 사례(10,000원, 3개)를 그대로 옮기는 것부터 시작하세요.

  2단계  split_refund(total, n) 을 올바르게 구현한다.
         - 원 단위 정수만 씁니다. 결과는 길이 n 의 리스트.
         - 합계는 반드시 total 과 같아야 합니다.
         - 금액은 최대한 고르게: 가장 큰 몫과 가장 작은 몫의 차이는 1원 이하.
         - 남는 원은 앞쪽 상품부터 1원씩 얹습니다. 예: split_refund(10, 3) == [4, 3, 3]

채점은 "테스트가 버그를 잡는가"와 "수정이 여러 입력에서 옳은가"를 따로 확인합니다.
"""


def split_refund_buggy(total: int, n: int) -> list[int]:
    """버그가 있는 현재 구현. 고치지 말고 그대로 두세요(채점에 씁니다)."""
    share = total // n
    return [share] * n


def test_reproduces_bug(split) -> None:
    parts = split(10_000, 3)
    assert sum(parts) == 10_000, f"합계가 10,000원이어야 하는데 {sum(parts)}원입니다"
    assert parts == [3_334, 3_333, 3_333], f"남는 1원은 첫 상품에 얹어야 합니다: {parts}"


def split_refund(total: int, n: int) -> list[int]:
    share, rest = divmod(total, n)
    return [share + 1 if i < rest else share for i in range(n)]


# ---- 자가 채점 ---------------------------------------------------------------
def _outcome(test, impl) -> str:
    """테스트를 impl 에 대해 돌려 'pass' / 'fail' / 'error: ...' 를 돌려준다."""
    try:
        test(impl)
    except AssertionError:
        return "fail"
    except Exception as e:  # noqa: BLE001
        return f"error: {type(e).__name__}: {e}"
    return "pass"


# 1) 수정이 옳은가: 여러 입력에서 성질을 확인한다
for total, n in [(10_000, 3), (10, 3), (9, 3), (0, 4), (1, 5), (99_999, 7), (50_000, 1), (7, 7), (123_457, 10)]:
    parts = split_refund(total, n)
    assert isinstance(parts, list) and len(parts) == n, f"split_refund({total}, {n}) 은 길이 {n} 의 리스트여야 합니다: {parts!r}"
    assert all(isinstance(p, int) and not isinstance(p, bool) for p in parts), f"금액은 원 단위 정수여야 합니다: {parts!r}"
    assert sum(parts) == total, f"split_refund({total}, {n}) 의 합계가 {sum(parts)}원입니다. {total}원이어야 합니다"
    assert max(parts) - min(parts) <= 1, f"split_refund({total}, {n}) 이 고르게 나뉘지 않았습니다: {parts}"
    assert parts == sorted(parts, reverse=True), f"남는 원은 앞쪽 상품부터 얹어야 합니다: {parts}"
assert split_refund(10, 3) == [4, 3, 3], "split_refund(10, 3) 은 [4, 3, 3] 이어야 합니다"

# 2) 재현 테스트가 버그를 잡는가: 버그 구현에서는 '빨강'
red = _outcome(test_reproduces_bug, split_refund_buggy)
assert not red.startswith("error"), f"재현 테스트가 assert 가 아닌 예외로 죽었습니다({red}). split(total, n) 을 호출해 assert 로 검증하세요"
assert red == "fail", "재현 테스트가 버그 있는 구현에서도 통과합니다. 티켓의 사례(10,000원, 3개)에서 합계를 assert 로 검증하세요"

# 3) 재현 테스트가 올바른 구현에서는 '초록'인가 (assert False 같은 테스트를 걸러 낸다)
green = _outcome(test_reproduces_bug, split_refund)
assert green == "pass", f"재현 테스트가 올바른 구현에서도 실패합니다({green}). 테스트의 기대값을 다시 확인하세요"

# 4) 테스트가 구현을 실제로 호출하는가
calls: list[tuple] = []


def _spy(total, n):
    calls.append((total, n))
    return split_refund(total, n)


test_reproduces_bug(_spy)
assert calls, "재현 테스트가 전달받은 split 함수를 호출하지 않습니다. split(total, n) 을 불러 결과를 검증하세요"

print("✅ 모든 테스트 통과!")
