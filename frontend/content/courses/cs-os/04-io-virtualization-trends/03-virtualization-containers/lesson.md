---
title: "가상화와 컨테이너"
summary: "하이퍼바이저가 CPU·메모리·I/O를 가상의 하드웨어로 보이게 하는 원리와, 컨테이너가 네임스페이스·cgroup·rootfs로 만들어지는 과정을 비교합니다. Docker의 실제 구성요소, 컨테이너 격리의 한계, 그리고 microVM·gVisor·Kata가 그 한계를 어떻게 보완하는지 다룹니다."
duration: 60
level: 중급
tags: [os, virtualization, container, namespace, cgroup, docker, microvm, gvisor]
requiresKey: false
objectives:
  - "하이퍼바이저가 CPU·메모리·I/O를 가상화하는 원리와 하드웨어 지원(VT-x·AMD-V·EPT)의 역할을 설명할 수 있다"
  - "네임스페이스와 cgroup v2가 각각 무엇을 격리하고 제한하는지 구분할 수 있다"
  - "컨테이너가 작은 VM이 아니라 커널을 공유하는 프로세스 집합임을 설명하고 격리 한계를 판단할 수 있다"
  - "이미지 레이어·overlayfs·containerd·runc가 컨테이너 실행에서 맡는 역할을 설명할 수 있다"
  - "microVM·gVisor·Kata의 격리와 성능 trade-off를 비교해 워크로드에 맞는 런타임을 선택할 수 있다"
---

## 왜 필요한가요?

한 SaaS 회사가 고객별로 격리된 실행 환경을 제공한다고 가정합니다. 처음에는 "컨테이너는 가상 머신보다 가볍다"는 이유로 모든 고객 워크로드를 같은 노드의 컨테이너로 돌렸습니다. 어느 날 한 고객의 컨테이너가 `CAP_SYS_ADMIN`을 가지고 호스트의 `/proc`을 읽고 다른 컨테이너의 정보를 볼 수 있다는 제보가 들어왔습니다. 조사해 보니 그 컨테이너는 디버깅 편의를 위해 `privileged: true`로 배포되어 있었습니다. 사실상 호스트 root와 다름없는 권한이었습니다.

또 다른 날에는 같은 노드의 한 파드가 메모리 한도 없이 돌다가 노드 메모리를 모두 소진해, 옆 파드들이 OOM killer에 의해 연쇄적으로 죽었습니다. 컨테이너를 "격리된 작은 컴퓨터"로 믿었지만, 실제로는 **같은 커널을 공유하는 프로세스**였고 자원 제한도 커널의 cgroup에 의존했습니다.

이 글은 두 가지 질문에 답합니다. 가상 머신은 어떻게 서로 다른 운영체제를 같은 하드웨어에서 돌리는가? 그리고 컨테이너는 정확히 무엇으로 만들어지며, 어디까지 격리되는가? 이 차이를 알면 "컨테이너로 충분한가, microVM이 필요한가"를 감이 아니라 위협 모델과 비용으로 판단할 수 있습니다.

## 핵심 개념 1: 가상화란 무엇인가

**가상화(virtualization)** 는 하나의 물리 머신 위에 여러 개의 가상 머신(VM)을 올리는 기술입니다. 각 VM은 자신만의 가상 CPU, 메모리, 디스크, 네트워크 카드를 가지고, 그 안에서 수정하지 않은 운영체제를 부팅할 수 있습니다.

이를 가능하게 하는 소프트웨어가 **하이퍼바이저(hypervisor, VMM)** 입니다. 하이퍼바이저는 게스트 커널의 명령을 받아 실제 하드웨어에서 실행하면서, 위험한 명령은 가로챕니다.

### CPU 가상화: trap-and-emulate와 하드웨어 지원

초기 x86에는 가상화가 어려운 구조적 문제가 있었습니다. 게스트 커널은 자신이 커널 모드라고 믿고 특권 명령을 실행하지만, 실제로는 사용자 모드에서 돌고 있습니다. 특권 명령을 실행하면 CPU가 트랩을 발생시키고, 하이퍼바이저가 가로채 에뮬레이션합니다. 이것이 **trap-and-emulate**입니다.

문제는 모든 명령이 깔끔하게 트랩되지 않는다는 점입니다. 일부 명령은 사용자 모드에서 실행해도 트랩 없이 조용히 다른 결과를 냅니다. 초기에는 이런 명령을 동적으로 번역하는 **바이너리 변환(binary translation)** 이나, 게스트 커널을 수정해 하이퍼바이저 호출을 직접 하게 하는 **반가상화(paravirtualization)** 로 우회했습니다.

2000년대 중반 Intel VT-x와 AMD-V가 등장하면서 상황이 바뀌었습니다. CPU에 **루트 모드(root mode)** 와 **비루트 모드(non-root mode)** 라는 두 가지 실행 모드가 생겼고, 하이퍼바이저는 루트 모드에서, 게스트 커널은 비루트 모드에서 실행됩니다. 게스트가 특권 명령을 실행하거나 특정 이벤트를 만나면 **VM exit**가 발생해 하이퍼바이저로 제어가 넘어갑니다. VM exit는 비싸므로, 하이퍼바이저는 가능한 한 exit를 줄이도록 설계합니다.

### 메모리 가상화: 그림자 페이지 테이블에서 EPT/NPT로

게스트 커널은 자신의 가상 주소를 물리 주소로 매핑하는 페이지 테이블을 관리합니다. 그런데 게스트가 보는 "물리 주소"는 실제 하드웨어의 물리 주소가 아닙니다. 하이퍼바이저는 이중 매핑을 처리해야 합니다.

- **그림자 페이지 테이블(shadow page table)**: 게스트의 페이지 테이블을 하이퍼바이저가 관찰해 실제 매핑을 별도로 유지합니다. 게스트가 페이지 테이블을 바꿀 때마다 하이퍼바이저가 개입해야 해 비쌉니다.
- **중첩 페이징(nested paging)**: Intel EPT, AMD NPT가 하드웨어에서 게스트 주소 → 게스트 물리 주소 → 호스트 물리 주소 변환을 한 번에 처리합니다. VM exit를 크게 줄였습니다.

메모리는 **오버커밋(overcommit)** 될 수 있습니다. VM에 8GiB를 할당했지만 실제로는 더 적은 페이지를 물리 메모리에 올리고, 부족하면 **벌루닝(ballooning)** 으로 게스트에게 페이지를 반납하게 하거나 스왑합니다. KSM(Kernel Samepage Merging)은 여러 VM의 동일한 페이지를 하나로 합쳐 메모리를 절약합니다. 이 모든 기법은 편의와 밀도를 높이지만, 성능 예측 가능성을 낮춥니다.

### I/O 가상화: 에뮬레이션에서 패스스루까지

I/O는 가상화에서 가장 비싼 부분입니다. 방법은 크게 네 가지입니다.

| 방식 | 동작 | 장점 | 단점 |
|---|---|---|---|
| 완전 에뮬레이션 | 하이퍼바이저가 가상 장치를 흉내 | 수정 없는 게스트 | 느림, CPU 사용 많음 |
| virtio | 게스트와 호스트가 공유 메모리 링으로 통신 | 빠르고 표준화됨 | 게스트에 드라이버 필요 |
| SR-IOV | 물리 장치를 여러 가상 기능으로 분할 | 거의 네이티브 성능 | 장치·드라이버 지원 필요 |
| VFIO 패스스루 | 물리 장치를 VM에 직접 할당 | 최고 성능 | VM 간 공유 불가, 마이그레이션 제약 |

**virtio**는 반가상화의 대표 사례입니다. 게스트 드라이버가 "이 버퍼에 데이터를 넣었으니 보내 달라"고 공유 링에 표시하면, 호스트의 `vhost`가 이를 처리합니다. 에뮬레이션보다 훨씬 적은 VM exit로 같은 일을 합니다.

```mermaid
flowchart TB
    subgraph VM["가상 머신"]
        A1["애플리케이션"] --> G1["게스트 커널"]
        G1 --> V1["가상 CPU·메모리·virtio"]
        V1 --> H1["하이퍼바이저 (KVM)"]
    end
    subgraph CT["컨테이너"]
        A2["애플리케이션"] --> R2["rootfs (overlayfs)"]
        R2 --> N2["namespace + cgroup"]
        N2 --> H2["호스트 커널 (공유)"]
    end
    H1 --> HW["물리 하드웨어"]
    H2 --> HW
```

### type 1과 type 2

- **type 1(bare-metal)**: 하이퍼바이저가 하드웨어 위에서 직접 실행됩니다. ESXi, Hyper-V, Xen이 대표적입니다. KVM은 리눅스 커널에 내장된 하이퍼바이저로, 커널이 type 1 역할을 한다고 보아 type 1에 분류하기도 합니다.
- **type 2(hosted)**: 일반 운영체제 위에서 애플리케이션처럼 실행됩니다. VirtualBox, VMware Workstation이 대표적입니다. 개발·테스트에 편하지만 호스트 커널을 거치므로 오버헤드가 있습니다.

## 핵심 개념 2: 컨테이너의 실체

컨테이너는 "가상 머신의 가벼운 버전"이 아닙니다. 정확히는 **호스트 커널을 공유하면서, 네임스페이스로 시야를 제한하고 cgroup으로 자원을 제한한 프로세스**입니다. 컨테이너 안에 별도의 커널이 있는 것이 아닙니다.

### 네임스페이스: 무엇이 보이는가

| 네임스페이스 | 격리하는 것 | 확인 |
|---|---|---|
| mount (`mnt`) | 마운트 지점과 파일 시스템 계층 | `/proc/<pid>/mountinfo` |
| PID (`pid`) | 프로세스 ID 공간 | `/proc/<pid>/status`의 `NSpid` |
| network (`net`) | 네트워크 인터페이스, 라우팅, 포트 | `ip netns`, `/proc/<pid>/ns/net` |
| UTS | 호스트 이름과 도메인 이름 | `hostname` |
| IPC | System V IPC, POSIX 메시지 큐 | `ipcs` |
| user | UID/GID 매핑 | `/proc/<pid>/uid_map` |
| cgroup | cgroup 계층의 루트 | `/proc/<pid>/cgroup` |
| time | 부팅 시간, monotonic clock 오프셋 | `uname` 계열 도구 |

`unshare` 명령으로 직접 확인할 수 있습니다.

```bash
# 새 PID·mount·network 네임스페이스에서 셸 실행
sudo unshare --pid --mount --net --fork --mount-proc bash
ps aux          # PID 1 이 셸이고, 호스트 프로세스는 보이지 않는다
ip addr         # loopback 만 있고, 새 인터페이스를 만들 수 있다
```

네임스페이스는 "보이는 범위"를 바꿉니다. 하지만 커널 자체를 바꾸지는 않습니다. 컨테이너 안에서 커널 버전을 바꾸거나 다른 커널 모듈을 로드할 수 없습니다.

### cgroup: 얼마나 쓸 수 있는가

**cgroup(control group)** 은 프로세스 그룹의 자원 사용을 계량하고 제한합니다. cgroup v2에서는 컨트롤러가 계층적으로 붙습니다.

| 컨트롤러 | 대표 파일 | 의미 |
|---|---|---|
| cpu | `cpu.max`, `cpu.weight` | 대역폭 상한(쿼터/주기), 상대적 가중치 |
| memory | `memory.max`, `memory.high`, `memory.swap.max` | 하드·소프트 한도, 스왑 한도 |
| io | `io.max`, `io.weight` | 장치별 IOPS·대역폭·가중치 |
| pids | `pids.max` | 프로세스·스레드 수 상한 |
| cpuset | `cpuset.cpus`, `cpuset.mems` | 사용할 CPU·NUMA 노드 |
| hugetlb | `hugetlb.*.max` | 대형 페이지 사용량 |
| rdma | `rdma.max` | RDMA 자원 |

```bash
# cgroup v2 의 CPU·메모리 제한을 직접 확인
cat /sys/fs/cgroup/myapp/cpu.max        # 예: 50000 100000 → 주기 100ms 중 50ms
cat /sys/fs/cgroup/myapp/memory.max     # 예: 536870912 → 512MiB
cat /sys/fs/cgroup/myapp/memory.current
cat /sys/fs/cgroup/myapp/pids.current
```

`cpu.max`는 **쿼터/주기**입니다. 예를 들어 `50000 100000`은 100ms마다 50ms의 CPU 시간을 준다는 뜻으로, 대략 0.5코어에 해당합니다. 이 제한은 스레드 수와 무관하게 적용되므로, 여러 스레드가 동시에 돌다가 쿼터를 다 쓰면 **주기 끝까지 강제로 멈춥니다(CPU throttling)**. 지연 시간에 민감한 서비스에서 CPU limit을 너무 낮게 잡으면 p99가 튀는 이유입니다.

`memory.max`에 도달하면 커널은 cgroup 안에서 메모리를 회수하려 하고, 그래도 부족하면 해당 cgroup의 프로세스를 OOM killer로 죽입니다. 페이지 회수와 OOM의 원리는 [가상 메모리](/courses/cs-os/03-memory-storage/03-virtual-memory)에서 더 깊게 다룹니다. 컨테이너의 종료 코드 137은 `SIGKILL`을 뜻하며, 호스트 OOM과 cgroup OOM을 구분해서 봐야 합니다.

### rootfs와 이미지

컨테이너의 파일 시스템은 이미지에서 옵니다. 이미지는 애플리케이션 바이너리, 라이브러리, 설정, 기본 디렉터리 구조를 담은 **읽기 전용 레이어의 묶음**입니다. 컨테이너를 시작하면 런타임은 레이어들을 **overlayfs**로 겹쳐 하나의 루트 파일 시스템처럼 보이게 합니다.

- **lowerdir**: 읽기 전용 이미지 레이어들
- **upperdir**: 컨테이너가 쓰는 쓰기 가능 레이어
- **merged**: 사용자에게 보이는 합쳐진 뷰

컨테이너가 이미지의 파일을 수정하면 overlayfs는 그 파일을 upperdir로 복사한 뒤 수정합니다(**copy-up**). 그래서 큰 파일을 컨테이너 안에서 조금만 고쳐도 전체 파일 복사가 일어날 수 있습니다. 로그를 이미지 안의 경로에 쓰는 습관이 위험한 이유이기도 합니다. 로그는 표준 출력/에러로 보내고, 영속 데이터는 볼륨에 둡니다.

### Docker의 실제 구성

"도커 컨테이너"라고 부르지만, 실행 경로에는 여러 구성요소가 있습니다.

```text
docker CLI
   │  (REST API)
   ▼
dockerd (이미지 빌드, 네트워크·볼륨 관리)
   │  (gRPC)
   ▼
containerd (컨테이너 수명, 이미지 전송)
   │
   ▼
containerd-shim ── runc (OCI 런타임)
   │                  │
   │                  ▼
   │               namespace·cgroup 설정, pivot_root, exec
   ▼
컨테이너 프로세스
```

- **OCI 이미지 스펙**: 레이어와 설정(엔트리포인트, 환경변수, 볼륨)을 정의합니다.
- **OCI 런타임 스펙**: 컨테이너를 만들 때 필요한 네임스페이스, cgroup, 마운트, capability를 정의합니다.
- **runc**: 스펙을 읽고 실제로 `clone`·`pivot_root`·`exec`를 수행하는 저수준 런타임입니다.
- **containerd**: 이미지 풀, 스냅샷, 태스크 관리를 담당합니다.
- **dockerd**: 사용자 친화적 API와 빌드 기능을 제공합니다.

쿠버네티스는 Docker를 직접 쓰지 않고 CRI(Container Runtime Interface)를 통해 containerd나 CRI-O와 통신합니다. "Docker를 없앤다"는 말은 이미지 형식(OCI)과 런타임 표준이 남고, dockerd라는 중간 계층이 빠진다는 뜻에 가깝습니다.

## 핵심 개념 3: 컨테이너 격리의 한계

컨테이너는 강력한 도구지만, **보안 경계로서는 VM보다 약합니다**. 이유는 커널을 공유하기 때문입니다.

- **커널 취약점**: 호스트 커널의 권한 상승 취약점은 모든 컨테이너에 영향을 줍니다. VM이라면 게스트 커널과 하이퍼바이저라는 추가 경계가 있습니다.
- **과도한 capability**: 기본 Docker 컨테이너도 여러 capability를 가집니다. `--privileged`는 거의 모든 capability와 장치 접근을 주며, 사실상 호스트 root와 같습니다. `CAP_SYS_ADMIN`은 마운트·네임스페이스 조작 등 강력한 권한을 포함합니다.
- **호스트 경로 마운트**: `hostPath`로 `/var/run/docker.sock`이나 `/`를 마운트하면 컨테이너가 호스트를 조작할 수 있습니다.
- **procfs와 sysfs**: `/proc/sys`의 일부 값, `/sys`의 장치 정보가 노출될 수 있습니다. 마스킹과 읽기 전용 마운트가 필요합니다.
- **user namespace 미사용**: 컨테이너의 root가 호스트의 root와 같은 UID로 매핑되면, 탈출 시 피해가 커집니다. user namespace로 UID를 재매핑하면 완화됩니다.
- **커널 공격면**: 컨테이너 안에서 호출할 수 있는 시스템 콜이 많을수록 공격면이 넓습니다. seccomp로 필요한 콜만 허용합니다.

방어 계층은 다음과 같이 겹칩니다.

| 계층 | 도구 | 하는 일 |
|---|---|---|
| 권한 | capability, `no-new-privileges` | 필요한 권한만 부여 |
| 시스템 콜 | seccomp | 허용할 콜 목록 제한 |
| MAC | AppArmor, SELinux | 파일·네트워크 접근 정책 |
| 사용자 | user namespace, UID/GID | 호스트 UID와 분리 |
| 파일 시스템 | read-only rootfs, 마스킹 | 쓰기·민감 경로 차단 |
| 자원 | cgroup v2 | CPU·메모리·I/O·PID 제한 |
| 네트워크 | NetworkPolicy, eBPF | 통신 범위 제한 |

> [!IMPORTANT]
> "컨테이너는 보안 경계가 아니다"라는 말은 과장이지만 방향은 맞습니다. 신뢰할 수 있는 팀의 워크로드 사이에서는 충분한 격리이고, **적대적인 멀티테넌트**나 신뢰할 수 없는 코드를 실행할 때는 VM 수준의 경계가 필요합니다. 위협 모델이 "실수 방지"인지 "악의적 코드 격리"인지에 따라 답이 달라집니다.

## 핵심 개념 4: 더 강한 격리 — microVM과 gVisor

컨테이너의 가벼움과 VM의 격리를 함께 얻으려는 시도가 있습니다.

### microVM

**Firecracker**는 AWS가 개발한 오픈소스 VMM입니다. KVM을 사용해 아주 작은 가상 머신을 만들고, virtio 장치를 최소한만 제공합니다. 각 microVM은 자체 게스트 커널을 가지므로 커널 공유가 없습니다. 부팅이 빠르고 메모리 오버헤드가 작아, 서버리스 함수와 컨테이너 격리(Firecracker-containerd, Kata)에 쓰입니다. `jailer`라는 도구로 VMM 프로세스 자체의 권한과 파일 시스템을 제한합니다.

**Kata Containers**는 OCI 런타임처럼 동작하면서, 각 컨테이너(또는 파드)를 경량 VM 안에서 실행합니다. 사용자는 여전히 컨테이너 이미지를 쓰고, 런타임이 VM 경계를 추가합니다. 쿠버네티스에서는 `RuntimeClass`로 선택합니다.

### gVisor

**gVisor**는 다른 접근을 택합니다. 호스트 커널 대신 **사용자 공간에서 동작하는 커널(Sentry)** 이 게스트 애플리케이션의 시스템 콜을 처리합니다. 애플리케이션은 Sentry와 통신하고, Sentry가 필요한 실제 시스템 콜만 호스트 커널에 전달합니다. 파일 접근은 Gofer라는 별도 프로세스가 중개합니다.

장점은 호스트 커널의 공격면을 크게 줄인다는 것입니다. 단점은 모든 시스템 콜을 에뮬레이션하므로 시스템 콜이 많은 워크로드에서 느려질 수 있고, 일부 리눅스 기능이 완전히 호환되지 않는다는 점입니다. 플랫폼에 따라 `ptrace` 기반, `systrap`, KVM 기반 등으로 동작합니다.

```mermaid
flowchart LR
    C["일반 컨테이너<br/>호스트 커널 공유"] --> G["gVisor<br/>유저 공간 커널"]
    G --> M["microVM·Kata<br/>VM 경계"]
    M --> V["전통 VM<br/>전용 게스트 커널"]
    C -.->|"격리 강화, 비용·호환성 부담 증가"| V
```

| 방식 | 격리 경계 | 시작 비용 | 메모리 오버헤드 | 호환성 | 적합한 곳 |
|---|---|---|---|---|---|
| 일반 컨테이너 | 네임스페이스·cgroup | 매우 낮음 | 매우 낮음 | 높음 | 신뢰된 내부 서비스, 빌드·배치 |
| gVisor | 유저 공간 커널 | 낮음 | 중간 | 중간(시스템 콜 에뮬레이션) | 신뢰도 낮은 코드, CI 샌드박스 |
| microVM(Firecracker) | 하드웨어 가상화 | 낮음~중간 | 낮음~중간 | 높음(자체 커널) | 서버리스, 멀티테넌트 |
| 전통 VM | 하이퍼바이저 | 높음 | 높음 | 가장 높음 | 다른 OS, 강한 격리, 레거시 |

## 핵심 개념 5: 실무에서의 자원과 보안 설정

쿠버네티스에서 컨테이너를 운영할 때 자주 만나는 설정을 정리합니다.

- **requests와 limits**: requests는 스케줄링 기준, limits는 런타임 상한입니다. CPU limit은 `cpu.max`로, 메모리 limit은 `memory.max`로 변환됩니다. CPU limit을 너무 낮추면 스로틀링이 발생하고, 메모리 limit을 너무 낮추면 OOMKilled가 납니다.
- **QoS 클래스**: requests와 limits가 같으면 Guaranteed, 일부만 설정하면 Burstable, 둘 다 없으면 BestEffort입니다. BestEffort는 노드 압박 시 가장 먼저 희생됩니다.
- **ephemeral storage**: 컨테이너의 쓰기 레이어와 로그가 차지하는 공간입니다. 제한이 없으면 노드 디스크를 채워 다른 파드까지 죽일 수 있습니다.
- **securityContext**: `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, capability drop, seccomp 프로파일을 설정합니다.
- **이미지**: distroless나 최소 베이스 이미지로 공격면을 줄이고, 태그를 고정하며, 이미지 서명과 스캔을 함께 씁니다.

```yaml
# 쿠버네티스 파드의 안전한 기본값 예시
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault
resources:
  requests: { cpu: "500m", memory: "512Mi" }
  limits:   { cpu: "1",    memory: "1Gi" }
```

> [!CAUTION]
> `privileged: true`, `hostNetwork: true`, `hostPID: true`, `hostPath` 마운트는 편의를 위해 쓰기 쉽지만, 격리 경계를 사실상 없앱니다. 꼭 필요한 노드 에이전트(CNI, CSI, 로그 수집기)에만 제한적으로 허용하고, 일반 애플리케이션에는 쓰지 않습니다.

## 실무에서는

**워크로드의 신뢰 수준으로 런타임을 고릅니다.** 사내 서비스끼리는 일반 컨테이너로 충분한 경우가 많습니다. 외부 고객 코드, 플러그인, CI 작업처럼 악의적일 수 있는 코드는 gVisor나 microVM을 검토합니다. 규제·기밀 데이터는 기밀 컴퓨팅(다음 강의)까지 고려합니다. 격리를 강화할수록 시작 시간, 메모리, 시스템 콜 호환성, 디버깅 편의가 나빠지므로, 위협 모델과 측정으로 결정합니다.

**밀도와 이웃 소음(noisy neighbor)을 함께 봅니다.** 컨테이너를 많이 올리면 비용은 줄지만, CPU 스로틀링·메모리 회수·디스크 I/O 경합이 늘어납니다. cgroup 지표(`cpu.stat`의 `nr_throttled`, `throttled_usec`, `memory.events`)와 PSI(`/proc/pressure/*`)를 대시보드에 넣으면 "노드는 한가한데 서비스는 느린" 상황을 설명할 수 있습니다.

**이미지와 런타임을 재현 가능하게 유지합니다.** 이미지 다이제스트를 고정하고, 런타임 버전과 cgroup 드라이버(systemd vs cgroupfs)를 명시합니다. 노드 커널 버전이 다르면 같은 컨테이너도 다르게 동작할 수 있습니다. 특히 `io_uring`, eBPF, cgroup v2 기능은 커널 버전에 민감합니다.

**장애를 계층별로 분리합니다.** 컨테이너가 죽으면 (1) 애플리케이션 오류, (2) cgroup OOM·CPU 스로틀링, (3) 노드 압박, (4) 커널·런타임 문제를 순서대로 확인합니다. `kubectl describe pod`의 종료 이유, 노드의 커널 로그, cgroup 이벤트를 함께 봐야 합니다. "파드가 재시작되었다"만으로는 원인을 알 수 없습니다.

## 정리

- 가상화는 하이퍼바이저가 CPU·메모리·I/O를 가상 하드웨어로 보이게 하며, 하드웨어 지원(VT-x·AMD-V·EPT)이 trap-and-emulate의 비용을 크게 줄였습니다.
- 컨테이너는 호스트 커널을 공유하는 프로세스에 네임스페이스(보이는 범위)와 cgroup(자원 한도), rootfs를 씌운 것입니다. 별도의 커널이 없습니다.
- Docker는 CLI·dockerd·containerd·runc로 이어지는 도구 체인이며, 이미지는 OCI 레이어와 overlayfs로 구성됩니다.
- 컨테이너 격리는 편리하지만 커널 공유로 인해 VM보다 약합니다. capability·seccomp·user namespace·read-only rootfs로 보강하고, 적대적 코드에는 microVM·gVisor·Kata를 고려합니다.
- 실무에서는 requests/limits, QoS, cgroup 지표, 이미지 최소화, 안전한 securityContext를 함께 설계해야 합니다.

## 다음 강의 예고

마지막 강의에서는 **2026년 운영체제의 최신 흐름**을 다룹니다. eBPF가 관측과 보안, 스케줄링까지 어떻게 확장됐는지, sched_ext로 커널 스케줄러를 BPF 프로그램으로 바꾸는 의미, 커널에 들어온 Rust의 현재 위치, 기밀 컴퓨팅과 AI 워크로드가 운영체제에 던지는 새로운 요구를 정리합니다.

## 더 읽을거리

- [Linux kernel documentation: Control Group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [Linux kernel documentation: Namespaces](https://docs.kernel.org/namespaces/index.html)
- [Kubernetes: Linux kernel security constraints for Pods and containers](https://kubernetes.io/docs/concepts/security/linux-kernel-security-constraints/)
- [OCI Runtime Specification](https://github.com/opencontainers/runtime-spec)
- [Firecracker: Lightweight Virtualization for Serverless Applications](https://firecracker-microvm.github.io/)
- [gVisor documentation](https://gvisor.dev/docs/)
- [Kata Containers documentation](https://katacontainers.io/)
