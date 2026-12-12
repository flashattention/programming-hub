"""예제 3: Queue와 ThreadPoolExecutor"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
from threading import Thread


def worker(q: Queue, out: list) -> None:
    while True:
        item = q.get()
        try:
            if item is None:
                return
            out.append(item * 2)
        finally:
            q.task_done()


q: Queue = Queue()
out: list[int] = []
threads = [Thread(target=worker, args=(q, out)) for _ in range(4)]
for t in threads:
    t.start()
for i in range(10):
    q.put(i)
for _ in threads:
    q.put(None)
q.join()
for t in threads:
    t.join()
print("queue result:", sorted(out))


def fetch(i: int) -> str:
    return f"ok:{i}"


with ThreadPoolExecutor(max_workers=4) as pool:
    futures = {pool.submit(fetch, i): i for i in range(6)}
    results = [future.result() for future in as_completed(futures)]
print("executor:", results)
