---
title: "IPC와 시그널"
summary: "프로세스가 데이터를 주고받는 방법(파이프, 유닉스 소켓, 공유 메모리, 메시지 큐)을 복사 비용과 동기화 책임으로 비교합니다. 시그널의 발생·보류·전달 과정, 비동기 시그널 안전성, self-pipe와 signalfd, SIGTERM 기반 우아한 종료까지 실무 함정과 함께 다룹니다."
duration: 50
level: 중급
tags: [os, ipc, pipe, unix-socket, shared-memory, signal, sigterm]
requiresKey: false
objectives:
  - "파이프·유닉스 소켓·공유 메모리·메시지 큐를 복사 횟수와 동기화 책임 기준으로 비교할 수 있다"
  - "유닉스 도메인 소켓이 로컬 통신에서 TCP 루프백보다 유리한 이유와 경로 길이 제약을 설명할 수 있다"
  - "시그널의 발생·보류·차단·전달 상태와 표준 시그널과 실시간 시그널의 차이를 설명할 수 있다"
  - "시그널 핸들러에서 안전한 코드를 작성하고 self-pipe나 signalfd로 이벤트 루프에 통합할 수 있다"
  - "SIGTERM 기반 우아한 종료를 설계하고 SIGPIPE·EINTR·SIGCHLD를 올바르게 처리할 수 있다"
---

## 왜 필요한가요?

월요일 아침, 결제 서비스의 롤링 배포가 시작되었습니다. 새 파드가 준비되면 쿠버네티스는 기존 파드에 `SIGTERM`을 보내고, 30초의 유예 시간이 지나면 `SIGKILL`로 끝냅니다. 그런데 배포가 끝난 뒤 모니터링에 3%의 요청 실패가 찍혔습니다. 애플리케이션 로그에는 아무 예외도 없었습니다. 원인은 두 가지였습니다.

첫째, 서비스의 `SIGTERM` 핸들러가 종료 플래그를 세운 뒤 로그를 남기려고 했다가 락을 잡고 있는 다른 스레드와 얽혀 멈췄습니다. 핸들러가 비동기 시그널 안전(asynchronous-signal-safe)하지 않은 함수를 호출한 것입니다. 둘째, 살아 있는 동안 처리하던 요청을 끝내지 않고 곧바로 프로세스를 종료했습니다. 로드 밸런서가 파드를 목록에서 빼는 데 걸리는 시간과 애플리케이션이 연결을 정리하는 시간이 겹치지 않았습니다.

같은 주에 데이터 파이프라인에서는 다른 문제가 생겼습니다. 로그를 `app | grep | gzip`으로 흘려보내던 중 `gzip`이 죽자 `app`이 `SIGPIPE`를 받고 조용히 종료되었습니다. "왜 파이프라인 앞단이 사라졌지?"를 찾는 데 반나절이 걸렸습니다.

IPC와 시그널은 운영체제 수업에서 표로 외우는 주제처럼 보이지만, 현업에서는 **경계에서의 실패**로 나타납니다. 이 글은 프로세스 사이에 데이터를 어떻게 넘기고, 비동기 사건을 어떻게 안전하게 전달하며, 종료를 어떻게 합의할지를 다룹니다.

## 핵심 개념 1: IPC 수단 지도

프로세스는 기본적으로 서로의 주소 공간을 볼 수 없습니다. 데이터를 주고받으려면 커널이 마련한 통로를 써야 합니다.

| 수단 | 통신 범위 | 데이터 형태 | 복사 횟수(대략) | 동기화 책임 | 대표 용도 |
|---|---|---|---|---|---|
| 익명 파이프 | 부모-자식, 같은 파이프를 공유한 프로세스 | 바이트 스트림 | 2회 | 커널 버퍼가 흐름 제어 | 셸 파이프라인, 프로세스 풀 |
| FIFO(명명 파이프) | 같은 머신의 임의 프로세스 | 바이트 스트림 | 2회 | 커널 버퍼 | 간단한 로컬 큐 |
| 유닉스 도메인 소켓 | 같은 머신 | 스트림·데이터그램·시퀀스 패킷 | 2회 | 커널 버퍼, 프로토콜이 경계 유지 | 로컬 API, 프록시, systemd |
| TCP 루프백 | 같은 머신(네트워크 스택 경유) | 바이트 스트림 | 2회+ | 커널, TCP 상태 | 기존 HTTP 클라이언트 재사용 |
| 공유 메모리 | 같은 머신, 같은 커널 | 임의 바이트 | 0회(매핑 후) | 애플리케이션(락·세마포어) | 대용량 버퍼, DB 캐시 |
| 메시지 큐 | 같은 머신 | 메시지 경계 유지 | 2회 | 커널 | 우선순위 메시지 |
| `eventfd` | 같은 머신 | 64비트 카운터 | 0회에 가까움 | 커널 | 이벤트 루프 깨우기 |
| `signalfd` | 같은 머신 | 시그널을 fd로 | - | 커널 | 시그널을 epoll에 통합 |
| `pidfd` | 같은 머신 | 프로세스 핸들 | - | 커널 | 프로세스 수명 감시 |

**복사 횟수**는 성능 판단의 출발점입니다. 파이프에 쓰면 데이터가 커널 버퍼로 복사되고, 읽으면 사용자 버퍼로 다시 복사됩니다. 공유 메모리는 양쪽 프로세스가 같은 물리 페이지를 매핑하므로 매 접근마다 복사가 없습니다. 대신 "누가 언제 쓸 수 있는가"를 애플리케이션이 직접 조율해야 합니다.

**유닉스 도메인 소켓(Unix domain socket, UDS)** 은 로컬 통신에서 특히 유용합니다. TCP 루프백은 패킷을 만들고 체크섬을 계산하며 네트워크 스택을 통과하지만, UDS는 커널 안에서 바로 연결됩니다. 무엇보다 파일 디스크립터를 다른 프로세스에 넘길 수 있고(`SCM_RIGHTS`), 연결한 상대의 사용자 ID를 확인할 수 있습니다(`SO_PEERCRED`). Docker 데몬, systemd, 데이터베이스의 로컬 접속이 UDS를 쓰는 이유입니다.

> [!WARNING]
> UDS의 경로는 `sockaddr_un.sun_path` 크기 제한을 받습니다. 리눅스에서는 약 108바이트(널 문자 포함)입니다. 쿠버네티스 볼륨 경로가 길어지면 이 한도에 걸려 `bind: invalid argument`가 납니다. 추상 네임스페이스(`@name`)를 쓰면 파일 시스템 경로 길이에서 자유롭지만, 파일 권한 대신 네트워크 네임스페이스로 격리됩니다.

## 핵심 개념 2: 파이프와 유닉스 소켓 실전

파이프는 가장 오래되고 단순한 IPC입니다. `pipe()`가 돌려주는 두 fd 중 하나는 읽기, 하나는 쓰기입니다. 같은 fd를 `fork()`로 물려주면 부모와 자식이 통신할 수 있습니다.

```c
int fds[2];
if (pipe(fds) < 0) { perror("pipe"); return 1; }

pid_t pid = fork();
if (pid == 0) {
    close(fds[1]);                 /* 자식은 쓰기 끝을 닫는다 */
    char buf[256];
    ssize_t n;
    while ((n = read(fds[0], buf, sizeof buf)) > 0) {
        write(STDOUT_FILENO, buf, n);
    }
    _exit(0);
}
close(fds[0]);                     /* 부모는 읽기 끝을 닫는다 */
write(fds[1], "hello\n", 6);
close(fds[1]);                     /* 닫아야 자식이 EOF 를 본다 */
waitpid(pid, NULL, 0);
```

여기에는 실무에서 자주 놓치는 규칙이 있습니다.

- **쓰기 끝을 닫아야 읽는 쪽이 EOF를 봅니다.** 모든 쓰기 fd가 닫히기 전까지 `read()`는 0을 돌려주지 않습니다. 자식이 fd를 상속받아 들고 있으면 부모는 영원히 기다립니다.
- **파이프는 바이트 스트림입니다.** 메시지 경계가 없습니다. 100바이트를 한 번에 썼어도 읽는 쪽은 30바이트, 70바이트로 나눠 받을 수 있습니다. 메시지 단위가 필요하면 길이 헤더를 붙이거나 UDS의 `SOCK_SEQPACKET`을 씁니다.
- **버퍼가 가득 차면 쓰기가 블로킹됩니다.** 이것이 자연스러운 백프레셔입니다. 논블로킹으로 바꾸면 `EAGAIN`을 처리해야 합니다. 파이프 용량은 리눅스에서 보통 64KiB이지만 커널 설정과 `fcntl(F_SETPIPE_SZ)`로 달라집니다.
- **읽는 쪽이 모두 사라지면 쓰기는 `SIGPIPE`를 받습니다.** 기본 동작은 프로세스 종료입니다. 무시하려면 `signal(SIGPIPE, SIG_IGN)`을 설정하고 `write()`의 `EPIPE`를 처리합니다. 서버가 죽은 클라이언트에 응답을 쓰다가 통째로 죽지 않게 하려면 필수입니다.

유닉스 소켓은 파이프보다 표현력이 좋습니다. 스트림(`SOCK_STREAM`)은 TCP처럼 연결 지향이고, 데이터그램(`SOCK_DGRAM`)은 메시지 경계를 유지하며, 시퀀스 패킷(`SOCK_SEQPACKET`)은 연결 지향이면서 경계도 유지합니다.

```python
# 로컬 API 서버: UDS 로 listen 하고, 접속한 클라이언트의 UID 를 확인한다
import os, socket, struct

path = "/run/myapp/api.sock"
try:
    os.unlink(path)
except FileNotFoundError:
    pass

server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
server.bind(path)
os.chmod(path, 0o660)          # 파일 권한이 접근 제어의 일부다
server.listen(128)

conn, _ = server.accept()
raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED,
                      struct.calcsize("3i"))
peer_pid, peer_uid, peer_gid = struct.unpack("3i", raw)
```

(리눅스의 `struct ucred`는 PID·UID·GID 세 개의 정수입니다. 플랫폼에 따라 형식이 다를 수 있으므로 실제 코드에서는 헤더 정의를 확인해야 합니다.) 핵심은 UDS가 **파일 시스템 권한**과 **peer 자격 증명**을 제공한다는 점입니다. TCP 루프백에는 이런 기본 제공이 없어 애플리케이션 토큰에 의존해야 합니다.

파일 디스크립터 전달은 UDS만의 강력한 기능입니다. `sendmsg()`에 `SCM_RIGHTS` 제어 메시지를 붙이면 커널이 대상 프로세스에 같은 파일의 fd를 만들어 줍니다. 시스템d가 서비스에 소켓을 넘기거나, 프록시가 이미 열린 연결을 워커에 넘길 때 씁니다. 받는 쪽은 fd 번호가 아니라 **fd가 가리키는 객체**를 받는다는 점이 중요합니다. 파일 오프셋은 공유될 수 있으므로, 독립적인 읽기 위치가 필요하면 `dup`이 아니라 새로 `open`해야 합니다.

## 핵심 개념 3: 공유 메모리 — 가장 빠르고 가장 위험한 통로

공유 메모리는 커널 버퍼를 거치지 않습니다. 두 프로세스가 같은 물리 페이지를 각자의 주소 공간에 매핑하고, 그 메모리를 직접 읽고 씁니다.

```c
/* POSIX 공유 메모리: /dev/shm 에 이름이 붙은 객체를 만든다 */
int fd = shm_open("/orderbook", O_CREAT | O_RDWR, 0600);
ftruncate(fd, sizeof(struct book));
struct book *b = mmap(NULL, sizeof *b, PROT_READ | PROT_WRITE,
                      MAP_SHARED, fd, 0);
/* 이제 b 는 두 프로세스가 같은 페이지를 본다. 동기화는 별도로 해야 한다. */
```

복사가 없으므로 대용량 데이터에 빠릅니다. 하지만 다음을 직접 책임져야 합니다.

- **동기화**: 한쪽이 쓰는 동안 다른 쪽이 읽으면 찢어진 값(tearing)이나 일관성 없는 상태를 봅니다. 프로세스 간 뮤텍스(`PTHREAD_PROCESS_SHARED`), 세마포어, 또는 락 프리가 필요합니다. 락을 쓰더라도 메모리 순서와 가시성을 보장하는 원자 연산을 써야 합니다.
- **수명**: `shm_unlink()`는 이름을 지울 뿐, 매핑된 객체는 모든 프로세스가 닫을 때까지 살아 있습니다. 크래시한 프로세스가 남긴 공유 메모리는 재시작 후 오래된 상태를 그대로 보여 줄 수 있습니다. 초기화와 소유자 개념을 설계해야 합니다.
- **보안**: `/dev/shm`은 기본적으로 같은 사용자·같은 컨테이너의 프로세스가 접근할 수 있습니다. 민감한 데이터를 두면 안 되고, 컨테이너에서는 `/dev/shm` 크기 제한(기본 64MiB인 경우가 많음)에 걸릴 수 있습니다.
- **거짓 공유(false sharing)**: 서로 다른 변수가 같은 캐시 라인에 있으면, 논리적으로 독립된 두 프로세스가 캐시 라인을 두고 경쟁해 성능이 떨어집니다. 자주 쓰는 카운터는 캐시 라인 크기(보통 64바이트)로 정렬해 분리합니다.

공유 메모리는 "가장 빠른 IPC"라는 말로 도입하기 쉽지만, 실제 비용은 **동기화와 장애 복구**로 옮겨 갑니다. 초당 수백만 건의 작은 메시지가 아니라면 파이프나 UDS로 시작하고, 프로파일링에서 복사 비용이 확인될 때 공유 메모리를 검토하는 편이 안전합니다.

## 핵심 개념 4: 시그널의 동작

시그널은 "프로세스에 비동기적으로 전달되는 작은 사건"입니다. 데이터를 담기보다 **알림**에 가깝습니다. 커널은 시그널을 다음 상태로 관리합니다.

```mermaid
flowchart LR
    G["시그널 발생<br/>(kill, 커널, 하드웨어 예외)"] --> P{"프로세스가<br/>차단했는가?"}
    P -->|"아니오"| D["전달<br/>(핸들러 실행 또는 기본 동작)"]
    P -->|"예"| Q["보류(pending)<br/>비트 또는 큐에 기록"]
    Q -->|"sigprocmask 로 차단 해제"| D
    D --> H["핸들러가 끝나면<br/>중단된 코드로 복귀"]
    D --> X["기본 동작<br/>(종료·무시·코어 덤프·정지)"]
```

시그널 처리에는 세 가지 층이 있습니다.

- **전달(disposition)**: `signal()`/`sigaction()`으로 정한 동작. 기본값, 무시(`SIG_IGN`), 사용자 핸들러 중 하나입니다.
- **차단(mask)**: `sigprocmask()`로 특정 시그널의 전달을 잠시 막습니다. 차단된 시그널은 **보류**되고, 차단을 풀면 전달됩니다.
- **보류(pending)**: 아직 전달되지 않은 시그널. 표준 시그널(1~31)은 시그널별로 비트 하나만 두므로, 같은 시그널이 여러 번 발생하면 **하나로 합쳐집니다**. 실시간 시그널(`SIGRTMIN`~`SIGRTMAX`)은 큐에 쌓여 순서와 개수가 보존됩니다.

| 구분 | 표준 시그널 | 실시간 시그널 |
|---|---|---|
| 번호 | 1~31 | 32~64(플랫폼에 따라 다름) |
| 병합 | 같은 시그널은 하나로 합쳐짐 | 큐에 쌓임 |
| 순서 | 보장 없음 | 번호 순, 동일 번호는 발생 순 |
| 데이터 | 없음 | `sigqueue`로 정수 하나 동봉 가능 |
| 용도 | 종료·오류·제어 | 애플리케이션 이벤트 |

`SIGKILL`과 `SIGSTOP`은 차단하거나 핸들러를 붙일 수 없습니다. 커널이 강제로 종료·정지시키므로, "종료를 가로채 정리 작업을 한다"는 목적에는 쓸 수 없습니다. 그래서 우아한 종료는 `SIGTERM`으로 설계하고, 유예 시간이 지나면 `SIGKILL`을 받아들입니다.

시그널은 `fork()`와 `exec()`를 거치며 일부 속성이 바뀝니다. `fork()`한 자식은 부모의 핸들러와 마스크를 물려받지만, 보류 중인 시그널은 물려받지 않습니다. `exec()` 후에는 핸들러가 기본 동작으로 초기화되고, 무시 설정은 유지됩니다. 스레드에서는 시그널 **마스크는 스레드마다** 다르지만, **핸들러 설정은 프로세스 전체**가 공유합니다([스레드](/courses/cs-os/01-processes/04-threads) 참고). 프로세스에 보낸 시그널은 그 시그널을 막지 않은 스레드 중 하나가 받습니다. 멀티스레드 서버가 모든 작업 스레드에서 시그널을 막고 전용 스레드에서 `sigwait()`로 받는 이유입니다.

## 핵심 개념 5: 시그널 처리의 함정

시그널 핸들러는 **어느 시점에든** 실행될 수 있습니다. 애플리케이션이 `malloc()` 안에서 내부 락을 잡고 있는 순간에 핸들러가 실행되어 다시 `malloc()`을 호출하면 어떻게 될까요? 같은 락을 다시 잡으려다 교착 상태에 빠지거나 힙이 깨집니다. 이것이 **비동기 시그널 안전성** 문제입니다.

POSIX가 async-signal-safe로 규정한 함수는 제한적입니다. `write()`, `read()`, `close()`, `_exit()`, `kill()`, `sigprocmask()` 정도는 안전하지만, `printf()`, `malloc()`, `free()`, `pthread_mutex_lock()`, 대부분의 표준 라이브러리 함수는 안전하지 않습니다. 안전한 핸들러의 기본형은 다음과 같습니다.

```c
static volatile sig_atomic_t stop_requested = 0;

static void on_term(int sig) {
    (void)sig;
    stop_requested = 1;          /* 원자적 쓰기. 이것만으로는 부족할 때가 있다 */
}

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = on_term;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;              /* SA_RESTART 를 켤지 결정한다 */
    sigaction(SIGTERM, &sa, NULL);

    while (!stop_requested) {
        /* 메인 루프: 실제 정리 작업은 여기서 한다 */
    }
    cleanup_and_exit();
}
```

이 패턴도 완벽하지 않습니다. 메인 루프가 `poll()`이나 `read()`에서 잠들어 있으면 플래그만 세워서는 깨어나지 않습니다. 그래서 **self-pipe 트릭**을 씁니다. 핸들러는 `write()`로 파이프에 1바이트를 넣고, 메인 루프는 그 파이프를 epoll로 감시합니다. 시그널이 오면 fd가 준비되고, 이벤트 루프가 깨어나 안전하게 정리합니다. 리눅스에서는 `signalfd()`로 시그널 자체를 fd로 바꿔 epoll에 넣을 수도 있습니다.

```c
/* self-pipe: 핸들러는 write 만 하고, 이벤트 루프가 읽는다 */
static int sig_pipe[2];

static void on_term(int sig) {
    int saved = errno;
    unsigned char b = 1;
    (void)!write(sig_pipe[1], &b, 1);   /* async-signal-safe */
    errno = saved;                      /* 핸들러가 errno 를 오염시키지 않게 */
}

/* 초기화: pipe2(sig_pipe, O_NONBLOCK | O_CLOEXEC); sig_pipe[0] 을 epoll 에 등록 */
```

`EINTR`도 자주 놓치는 부분입니다. 시그널 핸들러가 실행되면 느린 시스템 콜(`read`, `accept`, `poll`, `waitpid`)이 중단되어 `-1/EINTR`을 반환할 수 있습니다. `sigaction`에 `SA_RESTART`를 주면 일부 호출이 자동 재시작되지만, 모든 호출에 적용되지는 않습니다. 코드에서 `EINTR`을 "다시 시도"로 처리하는 습관이 필요합니다.

`SIGCHLD`는 자식 프로세스가 끝났을 때 옵니다. 기본 동작은 무시이지만, 좀비를 거두려면 `waitpid()`를 호출해야 합니다. `SIGCHLD`를 `SIG_IGN`으로 설정하면 리눅스가 자식을 자동으로 거둡니다. 여러 자식이 동시에 끝나면 `SIGCHLD`가 합쳐질 수 있으므로, 핸들러에서 한 번만 `waitpid()`를 호출하면 일부 좀비가 남습니다. `waitpid(-1, ..., WNOHANG)`을 반환값이 0 이하가 될 때까지 반복해야 합니다.

> [!CAUTION]
> 파이썬에서는 시그널 핸들러가 **메인 스레드**에서만 실행되고, 바이트코드 경계에서 실행됩니다. `asyncio`를 쓴다면 `loop.add_signal_handler()`가 이벤트 루프와 안전하게 통합됩니다. Go는 `signal.NotifyContext()`로 컨텍스트를 만들고, Node.js는 `process.on('SIGTERM')`을 씁니다. 언어 런타임마다 시그널을 처리하는 규칙이 다르므로, "C에서 이렇게 했다"를 그대로 옮기면 안 됩니다.

## 핵심 개념 6: 우아한 종료

쿠버네티스에서 파드를 종료하는 순서는 대략 다음과 같습니다.

```mermaid
sequenceDiagram
    participant K as kubelet
    participant E as Endpoints
    participant P as 파드
    participant A as 애플리케이션
    K->>E: 종료 시작, 엔드포인트 제거 요청
    K->>P: preStop 훅 실행 (설정한 경우)
    K->>A: SIGTERM 전달
    A->>A: 새 요청 받기 중단, 진행 중 요청 완료
    A->>A: 커넥션 풀·파일 정리, 종료
    K->>P: 유예 시간 초과 시 SIGKILL
```

여기서 중요한 것은 **"SIGTERM을 받았다"와 "트래픽이 끊겼다"가 동시에 일어나지 않는다**는 점입니다. 엔드포인트 제거는 비동기로 전파되고, kube-proxy나 로드 밸런서의 규칙 갱신에는 시간이 걸립니다. 애플리케이션이 SIGTERM을 받자마자 listen 소켓을 닫으면, 아직 자기에게 오는 요청을 거절해 502가 납니다.

실무 패턴은 다음과 같습니다.

1. SIGTERM을 받으면 **새 연결/새 작업 수락을 중단**하되, listen 소켓은 잠시 유지하거나 readiness를 먼저 false로 바꿉니다.
2. 진행 중인 요청이 끝날 때까지 기다립니다. 요청별 타임아웃과 전체 종료 데드라인을 둡니다.
3. `preStop`에 짧은 대기나 readiness 변경을 넣어 엔드포인트 전파 시간을 벌어 줍니다. 대기 시간은 클러스터와 서비스 규모에 맞게 측정합니다.
4. `terminationGracePeriodSeconds`를 애플리케이션의 최대 요청 시간보다 크게 잡습니다. 그보다 오래 걸리는 작업은 별도 큐로 넘깁니다.
5. 두 번째 SIGTERM이나 SIGINT는 "즉시 종료"로 처리해 운영자가 기다리지 않게 합니다.

```python
import asyncio, signal

async def main():
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    server = await asyncio.start_server(handle, "0.0.0.0", 8080)
    await stop.wait()

    server.close()                  # 새 연결 중단
    await server.wait_closed()
    await asyncio.wait_for(drain_inflight(), timeout=20)
    # 커넥션 풀, 파일, 텔레메트리 flush

asyncio.run(main())
```

## 실무에서는

**IPC 선택은 거리와 데이터 크기로 결정합니다.** 같은 머신의 프로세스라면 UDS가 기본값입니다. TCP 루프백은 기존 HTTP 클라이언트를 재사용해야 할 때만 씁니다. 대용량 버퍼를 공유해야 하고 동기화를 직접 설계할 수 있을 때 공유 메모리를 검토합니다. 네트워크를 건너야 한다면 이 글의 범위를 벗어나며, 재시도·멱등성·메시지 브로커를 함께 설계해야 합니다.

**프로토콜에는 경계와 버전이 필요합니다.** 파이프와 스트림 소켓은 바이트만 보장합니다. 길이 프리픽스, 구분자, 또는 `SOCK_SEQPACKET`으로 메시지 경계를 만들고, 첫 바이트에 버전을 두어 배포 중 구버전·신버전이 공존할 수 있게 합니다. 로컬 통신이라도 스키마 변경은 일어납니다.

**시그널은 "즉시 처리"가 아니라 "이벤트 루프에 알림"으로 설계합니다.** 핸들러에서는 플래그를 세우거나 self-pipe에 쓰는 정도만 하고, 실제 정리는 메인 루프에서 합니다. 로그를 핸들러 안에서 남기고 싶다면 `write()`로 미리 포맷한 바이트를 쓰거나, 별도 스레드/`signalfd`로 처리합니다.

**테스트는 실제로 종료해 봐야 합니다.** `kill -TERM <pid>`를 보내고, 진행 중 요청이 성공하는지, 종료 시간이 유예 시간 안에 들어오는지, 두 번째 시그널에 즉시 끝나는지 확인합니다. 쿠버네티스에서는 롤링 업데이트 중 5xx 비율을 대시보드로 봅니다. "핸들러를 등록했다"는 사실만으로는 우아한 종료가 보장되지 않습니다.

**관측**에서는 프로세스가 어떤 시그널을 받았는지, 종료 코드가 무엇인지(128+신호 번호), 마지막 로그가 어디까지 남았는지를 함께 봅니다. 종료 코드 137은 `SIGKILL`, 143은 `SIGTERM`입니다. OOM killer에 의해 죽은 경우도 137이므로, 커널 로그와 cgroup 이벤트를 함께 확인해야 합니다.

## 정리

- 파이프와 소켓은 커널 버퍼를 거쳐 두 번 복사하고, 공유 메모리는 복사가 없지만 동기화와 수명 관리를 애플리케이션이 책임집니다.
- UDS는 로컬 통신에서 TCP 루프백보다 가볍고, 파일 권한·peer 자격 증명·fd 전달을 제공합니다. 경로 길이 제한과 파일 시스템 권한을 함께 설계해야 합니다.
- 시그널은 발생·보류·차단·전달의 상태를 가지며, 표준 시그널은 병합되고 실시간 시그널은 큐에 쌓입니다.
- 핸들러에서는 async-signal-safe 함수만 호출하고, 실제 작업은 플래그·self-pipe·signalfd를 통해 이벤트 루프에서 처리합니다.
- 우아한 종료는 SIGTERM 수신, 트래픽 차단, 진행 중 작업 완료, 자원 정리의 순서로 설계하고, 유예 시간과 엔드포인트 전파 지연을 함께 고려합니다.

## 다음 강의 예고

다음 강의에서는 **가상화와 컨테이너**를 다룹니다. 하이퍼바이저가 CPU·메모리·I/O를 가상의 하드웨어로 보이게 하는 방법, 네임스페이스와 cgroup이 각각 무엇을 격리하고 제한하는지, 그리고 "컨테이너는 작은 VM"이라는 말이 왜 절반만 맞는지 살펴봅니다. 이 글에서 본 시그널과 종료 처리가 컨테이너 오케스트레이션에서 왜 더 까다로워지는지도 이어집니다.

## 더 읽을거리

- [signal(7) — Linux manual page](https://man7.org/linux/man-pages/man7/signal.7.html)
- [pipe(7) — Linux manual page](https://man7.org/linux/man-pages/man7/pipe.7.html)
- [unix(7) — Linux manual page](https://man7.org/linux/man-pages/man7/unix.7.html)
- [shm_overview(7) — Linux manual page](https://man7.org/linux/man-pages/man7/shm_overview.7.html)
- [Kubernetes: Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [The Linux Programming Interface — signals and IPC chapters](https://man7.org/tlpi/)
