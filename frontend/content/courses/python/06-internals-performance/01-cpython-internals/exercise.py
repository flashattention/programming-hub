"""과제: 코드 객체와 바이트코드를 분석하는 도구를 완성하세요.

1) opcode_counts(func) -> dict[str, int]
   - dis.get_instructions로 opname 빈도를 센다
2) constants(func) -> tuple
   - func.__code__.co_consts 반환
3) local_names(func) -> tuple
   - func.__code__.co_varnames 반환
4) has_loop(func) -> bool
   - opname에 FOR_ITER 또는 JUMP_BACKWARD가 있으면 True
5) eval_expression(expr: str, env: dict) -> object
   - compile(expr, "<expr>", "eval") 후 eval
   - 구문 오류는 그대로 SyntaxError

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import dis


def sample_loop(n: int) -> int:
    total = 0
    for i in range(n):
        total += i
    return total


def sample_add(a: int, b: int) -> int:
    return a + b


def opcode_counts(func) -> dict[str, int]:
    # TODO
    return {}


def constants(func) -> tuple:
    # TODO
    return ()


def local_names(func) -> tuple:
    # TODO
    return ()


def has_loop(func) -> bool:
    # TODO
    return False


def eval_expression(expr: str, env: dict) -> object:
    # TODO
    raise NotImplementedError("eval_expression을 구현하세요")


if __name__ == "__main__":
    try:
        counts = opcode_counts(sample_loop)
        assert counts.get("FOR_ITER", 0) >= 1, counts
        assert counts.get("RETURN_VALUE", 0) == 1, counts
        assert sum(counts.values()) == len(list(dis.get_instructions(sample_loop)))

        assert constants(sample_add) == (None,), constants(sample_add)
        assert local_names(sample_add) == ("a", "b"), local_names(sample_add)

        assert has_loop(sample_loop) is True
        assert has_loop(sample_add) is False

        assert eval_expression("x * 2 + 1", {"x": 20}) == 41
        try:
            eval_expression("x +", {"x": 1})
        except SyntaxError:
            pass
        else:
            raise AssertionError("잘못된 식은 SyntaxError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
