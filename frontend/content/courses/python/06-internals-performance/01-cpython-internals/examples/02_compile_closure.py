"""예제 2: compile·AST·클로저"""

import ast
import dis

source = "x * 2 + 1"
tree = ast.parse(source, mode="eval")
code = compile(tree, "<ast>", "eval")
print("eval:", eval(code, {"x": 20}))
print("ast type:", type(tree.body).__name__)
print("code consts:", code.co_consts)


def make_adder(n: int):
    def add(x: int) -> int:
        return x + n
    return add


adder = make_adder(10)
print("result:", adder(5))
print("freevars:", adder.__code__.co_freevars)
print("closure cells:", [cell.cell_contents for cell in adder.__closure__ or ()])
dis.dis(adder)
