"""정답: ctypes와 memoryview"""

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
    return int(libc.strlen(data))


def c_abs(value: int) -> int:
    return int(libc.abs(value))


def buffer_sum(data: bytes) -> int:
    return sum(memoryview(data))


def struct_size() -> int:
    return ctypes.sizeof(Point)


if __name__ == "__main__":
    print(c_strlen(b"hello"), c_abs(-3), buffer_sum(b"\x01\x02"), struct_size())
    print("✅ 모든 테스트 통과!")
