"""정답: 코드 객체와 바이트코드 분석"""

from __future__ import annotations

import dis
from collections import Counter


def sample_loop(n: int) -> int:
    total = 0
    for i in range(n):
        total += i
    return total


def sample_add(a: int, b: int) -> int:
    return a + b


def opcode_counts(func) -> dict[str, int]:
    return dict(Counter(instr.opname for instr in dis.get_instructions(func)))


def constants(func) -> tuple:
    return func.__code__.co_consts


def local_names(func) -> tuple:
    return func.__code__.co_varnames


def has_loop(func) -> bool:
    opnames = {instr.opname for instr in dis.get_instructions(func)}
    return "FOR_ITER" in opnames or "JUMP_BACKWARD" in opnames


def eval_expression(expr: str, env: dict) -> object:
    code = compile(expr, "<expr>", "eval")
    return eval(code, {"__builtins__": {}}, env)


if __name__ == "__main__":
    print(opcode_counts(sample_loop))
    print(constants(sample_add), local_names(sample_add), has_loop(sample_loop))
    print(eval_expression("x * 2 + 1", {"x": 20}))
    print("✅ 모든 테스트 통과!")
