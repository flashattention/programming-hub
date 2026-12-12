"""샌드박스 진입 래퍼. 서버가 `[unshare -rn --] python -I -S launch.py -- <cmd…>` 로 실행한다.

1. 새 네트워크 네임스페이스라면 루프백(lo)을 켠다 → 127.0.0.1 로 띄우는 로컬 서버 예제가 동작한다.
2. HUB_PROXY_UDS 가 있으면 127.0.0.1:<임의 포트> → 유닉스 소켓(키 주입 프록시) 포워더를 띄우고
   ANTHROPIC_BASE_URL / OPENAI_BASE_URL 을 그 주소로 맞춘다. 네트워크가 격리돼 있어도 LLM 호출만 나갈 수 있다.
3. 사용자 명령을 exec 한다.
"""

import os
import socket
import struct
import sys
import threading


def _loopback_up() -> None:
    try:
        import fcntl

        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        ifr = struct.pack("16sH14s", b"lo", 0, b"")
        flags = struct.unpack("16sH14s", fcntl.ioctl(s, 0x8913, ifr))[1]  # SIOCGIFFLAGS
        if not flags & 1:
            fcntl.ioctl(s, 0x8914, struct.pack("16sH14s", b"lo", flags | 1, b""))  # SIOCSIFFLAGS, IFF_UP
        s.close()
    except Exception:
        pass


def _pipe(a: socket.socket, b: socket.socket) -> None:
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def _forwarder(listener: socket.socket, uds: str) -> None:
    devnull = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(devnull, fd)
    while True:
        try:
            conn, _ = listener.accept()
            up = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            up.connect(uds)
        except OSError:
            continue
        threading.Thread(target=_pipe, args=(conn, up), daemon=True).start()
        threading.Thread(target=_pipe, args=(up, conn), daemon=True).start()


def main() -> None:
    cmd = sys.argv[sys.argv.index("--") + 1 :]
    _loopback_up()
    uds = os.environ.pop("HUB_PROXY_UDS", "")
    token = os.environ.pop("HUB_PROXY_TOKEN", "")
    providers = os.environ.pop("HUB_PROXY_PROVIDERS", "").split(",")
    if uds and token:
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(64)
        port = listener.getsockname()[1]
        if os.fork() == 0:
            try:
                _forwarder(listener, uds)
            finally:
                os._exit(0)
        listener.close()
        base = f"http://127.0.0.1:{port}/{token}"
        if "anthropic" in providers:
            os.environ["ANTHROPIC_BASE_URL"] = f"{base}/anthropic"
            os.environ["ANTHROPIC_API_KEY"] = "sk-ant-hub-sandbox-proxy"
        if "openai" in providers:
            os.environ["OPENAI_BASE_URL"] = f"{base}/openai/v1"
            os.environ["OPENAI_API_KEY"] = "sk-hub-sandbox-proxy"
    try:
        os.execvpe(cmd[0], cmd, os.environ)
    except OSError as e:
        sys.stderr.write(f"[Hub] 실행할 수 없습니다: {cmd[0]} ({e})\n")
        os._exit(127)


main()
