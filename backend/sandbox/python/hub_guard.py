"""샌드박스 Python 의 네트워크 이그레스 가드.

`unshare -rn` 이 동작하지 않는 환경(로컬 개발, 일부 컨테이너)에서도 사용자 코드가
외부로 나가지 못하게 하는 2차 방어선이다. 루프백(127.0.0.0/8, ::1, localhost)만 허용한다.

- `socket.getaddrinfo`: localhost 계열 외 이름 해석을 거부한다 (DNS 유출 차단).
- `socket.connect/sendto/sendmsg`: 루프백이 아닌 AF_INET/AF_INET6 주소를 거부한다.
- AF_UNIX 는 허용한다 (키 주입 프록시, 멀티프로세싱, 로컬 IPC).
- subprocess/fork 는 막지 않는다. 이 플랫폼의 동시성 강의가 multiprocessing 을 사용한다.
  외부 프로그램 실행 자체는 비root 컨테이너와 rlimit 로 제한한다.

한계: ctypes 로 libc 를 직접 호출하면 audit hook 을 우회할 수 있다. 따라서 이 가드는
네트워크 네임스페이스·비root 컨테이너를 대체하지 않고 보완한다.
"""

from __future__ import annotations

import ipaddress
import os
import socket
import sys

_ENV_FLAG = "HUB_SANDBOX"
_installed = False


def _deny(what: str) -> None:
    msg = f"[Hub] 보안 정책: {what} 은(는) 샌드박스에서 허용되지 않습니다."
    try:
        sys.stderr.write(msg + "\n")
    except Exception:
        pass
    raise PermissionError(msg)


def _loopback_host(host: str) -> bool:
    h = host.strip().lower().rstrip(".")
    if h in ("", "localhost", "localhost.localdomain", "ip6-localhost"):
        return True
    if h.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(h.split("%")[0])
        return ip.is_loopback or ip.is_unspecified
    except ValueError:
        return False


def _loopback_addr(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.split("%")[0])
        return ip.is_loopback or ip.is_unspecified
    except ValueError:
        return False


def install() -> None:
    global _installed
    if _installed or os.environ.get(_ENV_FLAG) != "1":
        return
    _installed = True

    def hook(event: str, args: tuple) -> None:
        if event == "socket.getaddrinfo":
            host = args[0]
            if host is None:
                return
            if isinstance(host, bytes):
                host = host.decode(errors="replace")
            if not _loopback_host(str(host)):
                _deny(f"호스트 '{host}' 이름 해석")
        elif event in ("socket.connect", "socket.sendto", "socket.sendmsg"):
            sock = args[0]
            address = args[1] if len(args) > 1 else None
            family = getattr(sock, "family", None)
            if family in (socket.AF_INET, socket.AF_INET6) and isinstance(address, tuple) and address:
                if not _loopback_addr(str(address[0])):
                    _deny(f"외부 주소 {address[0]} 로의 연결")

    sys.addaudithook(hook)


install()
