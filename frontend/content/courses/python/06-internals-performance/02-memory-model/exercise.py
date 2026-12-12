"""과제: 깊은 복사와 순환 참조 탐지를 구현하세요.

1) deep_copy(obj, memo=None)
   - list·dict·tuple·set을 재귀적으로 복사
   - 원시 값은 그대로 반환
   - memo로 같은 객체를 두 번 복사하지 않고 공유 관계를 보존
2) contains_cycle(obj) -> bool
   - list·dict·tuple·set 안에 자기 자신으로 이어지는 참조가 있으면 True
   - dict는 키와 값을 모두 검사

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations


def deep_copy(obj, memo: dict | None = None):
    # TODO
    raise NotImplementedError("deep_copy를 구현하세요")


def contains_cycle(obj, stack: set | None = None) -> bool:
    # TODO
    return False


if __name__ == "__main__":
    try:
        original = {"items": [{"sku": "P-100"}], "tags": {"급행"}}
        copied = deep_copy(original)
        assert copied == original
        assert copied is not original
        assert copied["items"] is not original["items"]
        assert copied["items"][0] is not original["items"][0]
        assert copied["tags"] is not original["tags"]

        copied["items"][0]["sku"] = "P-200"
        assert original["items"][0]["sku"] == "P-100", "원본이 변경되면 안 됩니다"

        shared = [1, 2]
        pair = [shared, shared]
        pair_copy = deep_copy(pair)
        assert pair_copy[0] is pair_copy[1], "공유 관계를 보존해야 합니다"
        assert pair_copy[0] is not shared

        assert deep_copy(42) == 42
        assert deep_copy("x") == "x"
        assert deep_copy(None) is None

        cyclic = []
        cyclic.append(cyclic)
        assert contains_cycle(cyclic) is True

        d = {}
        d["self"] = d
        assert contains_cycle(d) is True

        assert contains_cycle({"a": [1, 2]}) is False
        assert contains_cycle([{"a": 1}, {"b": 2}]) is False
        assert contains_cycle(42) is False

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
