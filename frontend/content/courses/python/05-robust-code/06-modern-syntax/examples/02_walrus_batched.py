"""예제 2: 왈러스, batched, Path.walk"""

import re
from itertools import batched
from pathlib import Path
from tempfile import TemporaryDirectory

line = "order=HB-8001 status=paid"
if m := re.search(r"order=(\S+)", line):
    print("order:", m.group(1))

values = [y for x in range(10) if (y := x * x) > 20]
print("squares:", values)

for chunk in batched([1, 2, 3, 4, 5], 2):
    print("chunk:", chunk)

with TemporaryDirectory() as tmp:
    base = Path(tmp)
    (base / "a").mkdir()
    (base / "a" / "x.txt").write_text("x", encoding="utf-8")
    (base / "b.txt").write_text("b", encoding="utf-8")
    for root, dirs, files in base.walk():
        print("walk:", root.relative_to(base), dirs, files)

total = 0
for pair in batched([10, 20, 30], 2):
    total += sum(pair)
print("batched sum:", total)
