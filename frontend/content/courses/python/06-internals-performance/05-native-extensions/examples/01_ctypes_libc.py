"""예제 1: ctypes로 libc 함수 호출"""

import ctypes

libc = ctypes.CDLL(None)

libc.strlen.argtypes = [ctypes.c_char_p]
libc.strlen.restype = ctypes.c_size_t
print("strlen:", libc.strlen(b"hello"))

libc.abs.argtypes = [ctypes.c_int]
libc.abs.restype = ctypes.c_int
print("abs:", libc.abs(-42))


class Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int)]


point = Point(3, 4)
print("point:", point.x, point.y, "size:", ctypes.sizeof(Point))
print("bytes:", bytes(point))
