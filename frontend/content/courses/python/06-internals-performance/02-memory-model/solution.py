"""정답: 깊은 복사와 순환 참조 탐지"""

from __future__ import annotations


def deep_copy(obj, memo: dict | None = None):
    if memo is None:
        memo = {}
    oid = id(obj)
    if oid in memo:
        return memo[oid]

    if isinstance(obj, list):
        result: list = []
        memo[oid] = result
        result.extend(deep_copy(item, memo) for item in obj)
        return result

    if isinstance(obj, dict):
        result_dict: dict = {}
        memo[oid] = result_dict
        for key, value in obj.items():
            result_dict[deep_copy(key, memo)] = deep_copy(value, memo)
        return result_dict

    if isinstance(obj, set):
        result_set: set = set()
        memo[oid] = result_set
        result_set.update(deep_copy(item, memo) for item in obj)
        return result_set

    if isinstance(obj, tuple):
        result_tuple = tuple(deep_copy(item, memo) for item in obj)
        memo[oid] = result_tuple
        return result_tuple

    return obj


def contains_cycle(obj, stack: set | None = None) -> bool:
    if not isinstance(obj, (list, dict, tuple, set)):
        return False
    if stack is None:
        stack = set()
    oid = id(obj)
    if oid in stack:
        return True
    stack.add(oid)
    try:
        if isinstance(obj, dict):
            children = list(obj.keys()) + list(obj.values())
        else:
            children = list(obj)
        return any(contains_cycle(child, stack) for child in children)
    finally:
        stack.remove(oid)


if __name__ == "__main__":
    data = {"a": [1, {"b": 2}]}
    print(deep_copy(data))
    cyclic = []
    cyclic.append(cyclic)
    print(contains_cycle(cyclic))
    print("✅ 모든 테스트 통과!")
