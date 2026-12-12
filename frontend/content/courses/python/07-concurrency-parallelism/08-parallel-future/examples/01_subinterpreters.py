"""예제 1: 서브인터프리터 생성, 실행, 큐 통신, 전역 상태 격리"""

import concurrent.interpreters as interpreters

COUNTER = 0


def bump(_: int) -> int:
    global COUNTER
    COUNTER += 1
    return COUNTER


def main() -> None:
    main_id = interpreters.get_current().id
    interp = interpreters.create()
    try:
        print("메인 id:", main_id)
        print("서브 id:", interp.id)

        values = [interp.call(bump, 0) for _ in range(3)]
        print("서브인터프리터 COUNTER:", values)
        print("메인 COUNTER:", COUNTER)

        queue = interpreters.create_queue()
        interp.prepare_main(q=queue, base=20)
        interp.exec("q.put(base + 22)")
        print("큐로 받은 값:", queue.get(timeout=5))

        result = interp.call(lambda: 6 * 7)
        print("call 결과:", result)
    finally:
        interp.close()

    assert values == [1, 2, 3], "서브인터프리터 안에서 상태가 누적되어야 합니다"
    assert COUNTER == 0, "메인 모듈의 전역 상태는 영향을 받지 않아야 합니다"
    assert result == 42


if __name__ == "__main__":
    main()
    print("서브인터프리터가 독립된 상태를 사용했습니다.")
