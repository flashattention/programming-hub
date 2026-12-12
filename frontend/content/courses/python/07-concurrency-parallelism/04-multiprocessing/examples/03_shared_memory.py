"""예제 3: shared_memory 로 큰 배열을 복사 없이 공유합니다.

부모가 공유 버퍼에 값을 쓰고, 자식이 이름으로 attach 해서 합계를 계산합니다.
"""

import array
import multiprocessing as mp
from multiprocessing import shared_memory


def sum_shared(name: str, count: int, out: mp.Queue) -> None:
    shm = shared_memory.SharedMemory(name=name)
    try:
        values = array.array("i")
        values.frombytes(bytes(shm.buf[: count * values.itemsize]))
        out.put(sum(values))
    finally:
        shm.close()


if __name__ == "__main__":
    values = array.array("i", range(1_000))
    shm = shared_memory.SharedMemory(create=True, size=values.itemsize * len(values))
    ctx = mp.get_context("spawn")
    out: mp.Queue = ctx.Queue()

    try:
        shm.buf[:] = values.tobytes()
        p = ctx.Process(target=sum_shared, args=(shm.name, len(values), out))
        p.start()
        total = out.get(timeout=10)
        p.join(timeout=10)
    finally:
        shm.close()
        shm.unlink()

    print("자식이 계산한 합계:", total)
    assert total == sum(values)
    assert p.exitcode == 0
    print("공유 메모리 블록을 정상적으로 해제했습니다.")
