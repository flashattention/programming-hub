"""예제 3: contextmanager·suppress·ExitStack"""

from contextlib import ExitStack, contextmanager, suppress


@contextmanager
def transaction(state: dict):
    snapshot = dict(state)
    print("BEGIN", state)
    try:
        yield state
    except Exception as e:
        state.clear()
        state.update(snapshot)
        print("ROLLBACK", state, "| 원인:", e)
        raise
    else:
        print("COMMIT", state)


state = {"balance": 1000}
try:
    with transaction(state) as s:
        s["balance"] -= 300
        raise RuntimeError("외부 오류")
except RuntimeError:
    pass
print("최종:", state)

with suppress(FileNotFoundError):
    open("does-not-exist.txt", encoding="utf-8")

print("suppress 이후 계속 실행")


@contextmanager
def resource(name: str):
    print("open", name)
    try:
        yield name
    finally:
        print("close", name)


with ExitStack() as stack:
    names = [stack.enter_context(resource(n)) for n in ("db", "cache", "file")]
    print("사용:", names)
print("모두 닫힘")
