"""예제 1: 코드 객체와 dis"""

import dis


def total(prices: list[int]) -> int:
    result = 0
    for price in prices:
        result += price
    return result


code = total.__code__
print("name:", code.co_name)
print("args:", code.co_argcount)
print("varnames:", code.co_varnames)
print("consts:", code.co_consts)
print("firstlineno:", code.co_firstlineno)

print("\n--- dis ---")
dis.dis(total)

print("\n--- instructions ---")
for instr in dis.get_instructions(total):
    if instr.opname in {"LOAD_FAST", "STORE_FAST", "FOR_ITER", "BINARY_OP", "RETURN_VALUE"}:
        print(instr.offset, instr.opname, instr.argrepr)
