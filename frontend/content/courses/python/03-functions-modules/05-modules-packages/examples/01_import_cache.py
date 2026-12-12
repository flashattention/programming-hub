"""예제 1: import 캐시와 모듈 정보"""

import math
import sys

print("math in sys.modules:", "math" in sys.modules)
import math as math_again

print("same object:", math is math_again)
print("name:", math.__name__)
print("file:", getattr(math, "__file__", None))
print("package:", getattr(math, "__package__", None))
print("pi:", round(math.pi, 4))

import json

print("json is cached:", sys.modules["json"] is json)
print("sqrt:", math.sqrt(9))
