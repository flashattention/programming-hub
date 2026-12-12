"""예제 1: 자료구조별 비용 비교"""

import heapq
import timeit
from collections import deque

setup = "data = list(range(20_000)); target = 19_999"
print("list in:", timeit.timeit("target in data", setup=setup, number=2_000))
print("set in:", timeit.timeit("target in set(data)", setup=setup, number=2_000))

setup_deque = "from collections import deque; d = deque(range(20_000))"
setup_list = "l = list(range(20_000))"
print("deque popleft:", timeit.timeit("d.popleft()", setup=setup_deque, number=2_000))
print("list pop(0):", timeit.timeit("l.pop(0)", setup=setup_list, number=2_000))

nums = [5, 1, 9, 3, 7, 2]
print("nlargest:", heapq.nlargest(3, nums))
print("nsmallest:", heapq.nsmallest(2, nums))

heap = [5, 1, 9, 3]
heapq.heapify(heap)
print("heap pop:", [heapq.heappop(heap) for _ in range(len(heap))])
