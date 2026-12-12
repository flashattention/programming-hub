"""예제 3: 순환 GC와 약한 참조"""

import gc
import weakref


class Node:
    def __init__(self, name: str):
        self.name = name
        self.peer: "Node | None" = None

    def __repr__(self) -> str:
        return f"Node({self.name})"


a = Node("a")
b = Node("b")
a.peer = b
b.peer = a
ref_a = weakref.ref(a)
print("before del:", ref_a())
del a, b
print("after del (weakref):", ref_a())
print("collected:", gc.collect())


class Session:
    def __init__(self, name: str):
        self.name = name


session = Session("s1")
cache = weakref.WeakValueDictionary()
cache["s1"] = session
print("cache before:", list(cache))
del session
print("cache after:", list(cache))

finalized = []
handle = weakref.finalize(Session("s2"), lambda: finalized.append(True))
print("finalize alive:", handle.alive)
del handle
print("finalized:", finalized)
