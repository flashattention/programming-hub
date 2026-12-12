"""과제: ctypes와 memoryview로 네이티브 경계를 다뤄 보세요.

1) c_strlen(data: bytes) -> int
   - libc strlen 호출
2) c_abs(value: int) -> int
   - libc abs 호출
3) buffer_sum(data: bytes) -> int
   - memoryview로 바이트 값을 모두 더한다
4) struct_size() -> int
   - c_int 두 개를 가진 ctypes.Structure의 크기

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import ctypes

libc = ctypes.CDLL(None)
libc.strlen.argtypes = [ctypes.c_char_p]
libc.strlen.restype = ctypes.c_size_t
libc.abs.argtypes = [ctypes.c_int]
libc.abs.restype = ctypes.c_int


class Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int)]


def c_strlen(data: bytes) -> int:
    # TODO
    return 0


def c_abs(value: int) -> int:
    # TODO
    return 0


def buffer_sum(data: bytes) -> int:
    # TODO
    return 0


def struct_size() -> int:
    # TODO
    return 0


if __name__ == "__main__":
    try:
        assert c_strlen(b"hello") == 5
        assert c_strlen(b"") == 0
        assert c_strlen("한빛".encode("utf-8")) == len("한빛".encode("utf-8"))

        assert c_abs(-42) == 42
        assert c_abs(7) == 7
        assert c_abs(0) == 0

        assert buffer_sum(b"\x01\x02\x03") == 6
        assert buffer_sum(b"") == 0

        assert struct_size() == ctypes.sizeof(Point)
        assert struct_size() == 2 * ctypes.sizeof(ctypes.c_int)
        point = Point(1, 2)
        assert (point.x, point.y) == (1, 2)

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
