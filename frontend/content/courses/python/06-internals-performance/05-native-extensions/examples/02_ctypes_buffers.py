"""예제 2: ctypes 배열·버퍼와 memoryview"""

import ctypes

IntArray = ctypes.c_int * 5
arr = IntArray(10, 20, 30, 40, 50)
print("array:", list(arr), "size:", ctypes.sizeof(arr))

buffer = ctypes.create_string_buffer(b"hello", 16)
print("buffer value:", buffer.value)
print("buffer raw:", bytes(buffer)[:5])

view = memoryview(b"\x01\x02\x03\x04")
print("memoryview:", list(view), "sum:", sum(view))
print("cast:", list(view.cast("B")))

ctypes.memmove(buffer, b"world", 5)
print("after memmove:", buffer.value)
