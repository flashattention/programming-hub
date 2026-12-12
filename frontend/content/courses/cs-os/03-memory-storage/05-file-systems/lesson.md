---
title: "파일 시스템"
summary: "이름이 붙은 데이터가 디스크에 어떻게 저장되는지 따라갑니다. 파일의 실체인 inode와 데이터 블록, 이름을 inode에 연결하는 디렉터리, 하드 링크와 심볼릭 링크의 차이, VFS와 마운트·overlayfs, 페이지 캐시와 writeback·fsync의 실제 의미, 그리고 권한 비트가 검사되는 순서까지 다룹니다."
duration: 60
level: 중급
tags: [os, filesystem, inode, vfs, fsync, page-cache, permissions, hardlink, symlink]
requiresKey: false
objectives:
  - inode와 데이터 블록, 디렉터리 항목의 역할을 구분해 파일 저장 구조를 설명할 수 있다
  - 하드 링크와 심볼릭 링크의 차이를 알고 unlink 후에도 공간이 남는 상황을 설명할 수 있다
  - VFS 객체와 마운트, overlayfs의 copy-up 동작을 설명할 수 있다
  - write·fsync·fdatasync가 보장하는 범위를 구분하고 rename 후 디렉터리 fsync가 필요한 이유를 설명할 수 있다
  - 권한 비트·umask·setuid·sticky 비트를 읽고 실제 접근 허용 여부를 판단할 수 있다
---

## 왜 필요한가요?

한 서비스가 `No space left on device`로 로그를 쓰지 못하기 시작했습니다. 그런데 `df -h`는 루트 파일 시스템이 40%만 찼다고 말합니다. 원인은 `df -i`에 있었습니다. 세션 파일 수백만 개가 **inode를 모두 소진**한 것입니다.

비슷한 날, 다른 팀은 로그 파일을 지웠는데도 디스크가 차 있는 것을 발견했습니다. `lsof +L1`을 보니 애플리케이션이 그 파일을 아직 열어 두고 있었습니다. 이름은 사라졌지만 inode와 데이터 블록은 살아 있었습니다.

또 다른 사고는 전원 장애였습니다. 설정 파일을 새 내용으로 바꾸고 `mv`로 교체했는데, 재부팅 후 파일이 0바이트가 되어 있었습니다. `write`는 성공했지만 내용이 디스크에 도달하기 전이었습니다.

세 사건 모두 **파일이라는 추상화의 내부**를 알아야 설명됩니다. 이 강의는 이름과 데이터 사이의 연결, 그 연결을 유지하는 구조와 규칙을 따라갑니다.

## 핵심 개념 1: 파일의 실체는 inode다

사용자에게 파일은 이름과 내용입니다. 파일 시스템 안에서는 둘이 분리되어 있습니다. 내용과 메타데이터는 **inode(아이노드, index node)** 에, 이름은 **디렉터리 항목(directory entry)** 에 있습니다.

inode는 파일 하나당 하나이고, 파일 시스템 안에서 **inode 번호**로 식별됩니다. ext4의 inode는 기본 256바이트이며, 대략 다음을 담습니다.

| 필드 | 내용 |
|---|---|
| 모드(mode) | 파일 종류(일반·디렉터리·심볼릭 링크·장치)와 권한 비트 |
| 소유자 | uid, gid |
| 크기 | 바이트 단위 길이 |
| 타임스탬프 | atime(접근), mtime(내용 수정), ctime(inode 변경) |
| 링크 수 | 이 inode를 가리키는 이름의 개수 |
| 블록 수 | 할당된 데이터 블록 수 |
| 데이터 위치 | extent(연속 구간) 트리 또는 블록 포인터 |
| 확장 속성 | xattr, ACL, 보안 레이블 위치 |

중요한 것은 **inode에 파일 이름이 없다**는 점입니다. 이름은 디렉터리에 있고, 디렉터리는 "이름 → inode 번호" 표입니다. 그래서 같은 inode를 가리키는 이름이 여러 개일 수 있고(하드 링크), 이름을 지워도 inode가 바로 사라지지 않습니다.

```text
$ ls -li /var/log/app.log
  131842 -rw-r----- 1 app app 1048576 Dec 13 09:12 /var/log/app.log
  ↑ inode 번호        ↑ 링크 수
```

`ls -li`의 첫 숫자가 inode 번호, 두 번째가 링크 수입니다. `stat`은 더 많은 정보를 보여 줍니다.

```text
$ stat /var/log/app.log
  File: /var/log/app.log
  Size: 1048576     Blocks: 2056       IO Block: 4096   regular file
Device: fd01h/64769d  Inode: 131842     Links: 1
Access: (0640/-rw-r-----)  Uid: ( 1000/   app)   Gid: ( 1000/   app)
```

`Blocks: 2056`은 512바이트 단위이므로 약 1MB이고, `IO Block: 4096`은 페이지 크기입니다. 파일 크기와 실제 할당 블록 수는 다를 수 있습니다. 희소 파일(sparse file)은 구멍을 실제 블록으로 채우지 않습니다.

### inode는 언제 만들어지나

inode 개수는 파일 시스템을 만들 때(`mkfs`) 정해집니다. ext4는 기본적으로 16KB당 inode 하나를 잡습니다. 1TB 디스크라면 약 6,500만 개입니다. 파일이 많아질 것 같으면 `mkfs.ext4 -i`로 비율을 낮춰 inode를 더 만들어야 하지만, inode도 공간을 차지하므로 무작정 늘릴 수는 없습니다. XFS는 inode를 필요할 때 동적으로 할당하므로 이 문제가 덜합니다.

> [!NOTE]
> `df -h`는 블록 사용량, `df -i`는 inode 사용량을 보여 줍니다. 작은 파일이 많은 서비스(메일 큐, 세션, 캐시)는 블록보다 inode가 먼저 고갈됩니다. 컨테이너 이미지처럼 파일 수가 많은 볼륨을 만들 때 특히 확인해야 합니다.

## 핵심 개념 2: 디렉터리와 경로 탐색

디렉터리도 파일입니다. 다만 내용이 "이름 + inode 번호 + 파일 종류" 항목의 나열이고, 커널이 그 내용을 직접 해석합니다. ext4의 디렉터리 항목은 inode 번호, 항목 길이, 이름 길이, 파일 종류, 이름으로 이루어집니다. 항목은 4바이트 경계로 정렬되고, 빈 공간은 재사용됩니다.

경로 `/home/app/logs/api.log`를 열면 커널은 루트부터 한 단계씩 내려갑니다.

```mermaid
flowchart TD
    P["/home/app/logs/api.log"] --> A["'/' 디렉터리에서<br/>'home' 항목 조회"]
    A --> B["/home inode 확인<br/>디렉터리인가? 권한은?"]
    B --> C["'app' 항목 조회"]
    C --> D["'logs' 항목 조회"]
    D --> E["'api.log' 항목 조회<br/>→ 최종 inode"]
    E --> F["권한 검사 후<br/>열린 파일 객체 생성"]
```

각 단계에서 커널은 디렉터리의 **실행(x) 권한**을 검사합니다. 디렉터리의 `x`는 "안을 들여다볼 수 있다", `r`은 "목록을 읽을 수 있다", `w`는 "항목을 만들거나 지울 수 있다"는 뜻입니다. `x` 없이 `r`만 있으면 이름 목록은 보이지만 파일에 접근할 수 없습니다.

경로 탐색 결과는 **dentry 캐시(dentry cache)** 에 남습니다. 같은 경로를 반복해서 여는 프로그램이 빠른 이유입니다. `rename`으로 이름을 바꾸면 관련 dentry가 무효화됩니다.

### rename이 원자적인 이유

POSIX에서 같은 파일 시스템 안의 `rename(old, new)`는 원자적입니다. 커널이 디렉터리 항목 두 개를 바꾸는 동안 다른 프로세스는 옛 이름이나 새 이름 중 하나만 봅니다. 설정 파일을 안전하게 교체하는 관용구가 여기서 나옵니다.

```bash
printf '%s\n' "$NEW_CONFIG" > /etc/app/config.tmp
fsync /etc/app/config.tmp          # 실제로는 파일 fd 에 fsync(2)
mv /etc/app/config.tmp /etc/app/config
```

`mv`가 다른 파일 시스템으로 넘어가면 이야기가 달라집니다. 복사 후 삭제로 구현되므로 원자적이지 않고, 중간에 실패하면 반쯤 쓴 파일이 남습니다. 같은 파일 시스템 안에서만 원자성을 기대해야 합니다.

디렉터리에 항목이 많아지면 선형 탐색이 느려집니다. ext4는 큰 디렉터리에 **htree(해시 B-트리)** 를 써서 이름으로 빠르게 찾습니다. 그래도 한 디렉터리에 수백만 파일을 넣는 것은 피하는 편이 좋습니다. 삭제·목록·백업 모두 느려집니다.

## 핵심 개념 3: 하드 링크와 심볼릭 링크

이름과 inode가 분리되어 있으므로 링크는 두 가지 방식으로 만들 수 있습니다.

| | 하드 링크 | 심볼릭 링크 |
|---|---|---|
| 만드는 법 | `ln target link` | `ln -s target link` |
| 실체 | 같은 inode를 가리키는 새 디렉터리 항목 | 대상 경로 문자열을 담은 별도 inode |
| inode 번호 | 대상과 같음 | 다름 |
| 다른 파일 시스템 | 불가 | 가능 |
| 대상 삭제 시 | 링크 수가 줄 뿐 데이터 유지 | 대상이 없으면 깨진 링크(dangling) |
| 디렉터리 | 일반적으로 불가 | 가능 |
| 권한 | 대상 inode의 권한 | 링크 자체 권한은 무시되고 대상 권한 적용 |

```text
$ ln report.txt report-hard
$ ln -s report.txt report-soft
$ ls -li report*
131900 -rw-r--r-- 2 app app 1024 ... report.txt
131900 -rw-r--r-- 2 app app 1024 ... report-hard   ← 같은 inode, 링크 수 2
131977 lrwxrwxrwx 1 app app    9 ... report-soft -> report.txt
$ rm report.txt
$ cat report-hard      # 여전히 읽힌다 (링크 수 1)
$ cat report-soft      # No such file or directory
```

### unlink의 진짜 의미

`rm`은 파일을 지우는 명령이 아니라 **이름을 지우는** 명령입니다. 커널의 `unlink`는 디렉터리 항목을 없애고 inode의 링크 수를 하나 줄입니다. 링크 수가 0이 되고 **열린 파일 디스크립터도 없을 때** 비로소 inode와 데이터 블록이 해제됩니다.

그래서 서두의 두 번째 사건이 일어납니다. 로그를 `rm`했는데 프로세스가 fd를 잡고 있으면 공간은 그대로입니다. `lsof +L1`(링크 수 0인 열린 파일)로 찾을 수 있고, 해당 프로세스를 재시작하거나 fd를 닫아야 공간이 돌아옵니다. 로그 로테이션은 `rm` 대신 `copytruncate`나 파일을 닫았다 다시 여는 방식(signal)을 씁니다.

> [!WARNING]
> 심볼릭 링크는 대상 경로를 그대로 따라갑니다. 공격자가 예측 가능한 임시 파일 경로에 심볼릭 링크를 미리 만들어 두면, 권한이 높은 프로세스가 그 경로에 쓰면서 다른 파일을 덮어쓸 수 있습니다. 임시 파일은 `mkstemp`처럼 원자적으로 만들고, 필요하면 `O_NOFOLLOW`로 링크를 거부합니다. 검사와 사용 사이에 대상이 바뀌는 TOCTOU 문제도 같은 부류입니다.

## 핵심 개념 4: VFS와 마운트

리눅스는 ext4, XFS, Btrfs, ZFS, tmpfs, NFS, procfs 등 서로 다른 파일 시스템을 같은 `open`/`read`/`write` 인터페이스로 다룹니다. 이 공통 인터페이스가 **VFS(가상 파일 시스템, Virtual File System)** 입니다. VFS는 네 가지 객체로 구성됩니다.

| 객체 | 역할 |
|---|---|
| **superblock** | 마운트된 파일 시스템 하나의 정보(블록 크기, 상태, 루트 inode) |
| **inode** | 파일 하나의 메타데이터와 데이터 위치 |
| **dentry** | 이름과 inode의 연결. 경로 탐색 결과를 캐시 |
| **file** | 열린 파일 하나. 현재 오프셋, 접근 모드, `file_operations` |

각 파일 시스템은 `super_operations`, `inode_operations`, `file_operations` 같은 함수 집합을 제공하고, VFS가 그것을 호출합니다. 그래서 `read()` 한 번이 ext4의 페이지 캐시 경로로도, NFS의 원격 호출로도 갈 수 있습니다.

```mermaid
flowchart TD
    APP["open / read / write / stat"] --> VFS["VFS<br/>(공통 인터페이스)"]
    VFS --> SB["superblock"]
    VFS --> IN["inode"]
    VFS --> DE["dentry 캐시"]
    VFS --> FI["file (fd)"]
    VFS --> PC["페이지 캐시"]
    SB --> E4["ext4"]
    SB --> XF["XFS"]
    SB --> BT["Btrfs"]
    SB --> TM["tmpfs"]
    SB --> OV["overlayfs"]
    SB --> NF["NFS"]
```

### 마운트

**마운트(mount)** 는 파일 시스템을 디렉터리 트리의 한 지점에 붙이는 것입니다. `mount /dev/sdb1 /data`는 sdb1의 루트를 `/data`에 연결합니다. 마운트 지점 아래의 원래 내용은 가려집니다.

```text
$ findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS /
TARGET SOURCE    FSTYPE OPTIONS
/      /dev/nvme0n1p2 ext4  rw,relatime,errors=remount-ro

$ findmnt /data
TARGET SOURCE    FSTYPE OPTIONS
/data  /dev/nvme1n1 xfs   rw,noatime,attr2,inode64
```

마운트는 **마운트 네임스페이스**로 프로세스마다 다를 수 있습니다. 컨테이너는 자기만의 마운트 트리를 갖고, 호스트의 `/proc`, `/sys` 일부를 읽기 전용으로 들여옵니다. `mount --bind`는 기존 디렉터리를 다른 위치에 다시 붙이는 것이고, 컨테이너 이미지의 볼륨 마운트가 이 방식입니다.

**overlayfs**는 여러 디렉터리를 하나로 겹쳐 보여 줍니다. 읽기 전용 하위층(lowerdir)과 쓰기 가능한 상위층(upperdir)을 합치고, 하위층의 파일을 수정하려 하면 **copy-up**으로 상위층에 복사한 뒤 고칩니다. 컨테이너 이미지가 가볍고 빠르게 시작되는 이유입니다. 다만 큰 파일을 조금 고쳐도 전체가 복사되므로 쓰기 패턴에 주의해야 합니다.

파일 시스템마다 성격이 다릅니다.

| 파일 시스템 | 특징 | 주 용도 |
|---|---|---|
| **ext4** | 성숙, 저널링, extent, 안정적 | 범용 리눅스 루트 |
| **XFS** | 큰 파일·높은 동시성, 지연 할당, 온라인 확장 | 대용량 데이터, 미디어 |
| **Btrfs** | CoW, 스냅샷, 서브볼륨, 체크섬 | 스냅샷·롤백이 필요한 곳 |
| **ZFS** | CoW, 풀, 체크섬, 압축·중복 제거 | NAS, 대용량 스토리지 |
| **tmpfs** | 메모리·스왑에 저장, 빠름, 재부팅 시 소멸 | `/tmp`, `/run`, 컨테이너 볼륨 |
| **overlayfs** | 여러 층을 합성, copy-up | 컨테이너 이미지 |
| **NFS** | 네트워크 파일 공유, 캐시 일관성 주의 | 공유 스토리지 |

## 핵심 개념 5: 페이지 캐시와 fsync

파일 읽기와 쓰기는 디스크와 직접 대화하지 않습니다. 커널이 파일 내용을 **페이지 캐시(page cache)** 에 올려 두고, 메모리에서 읽고 씁니다. 파일의 페이지는 `address_space` 객체로 관리되고, 같은 파일을 여러 프로세스가 열어도 캐시는 하나입니다. `mmap`한 파일도 같은 페이지를 공유합니다.

쓰기 경로는 다음과 같습니다.

1. `write()`가 페이지 캐시의 페이지를 수정하고 **dirty**로 표시한 뒤 반환합니다.
2. 백그라운드 writeback 스레드가 dirty 페이지를 디스크에 씁니다.
3. dirty 페이지가 일정 비율을 넘으면 쓰는 프로세스가 직접 writeback을 기다립니다(스로틀).

```text
$ sysctl vm.dirty_ratio vm.dirty_background_ratio vm.dirty_expire_centisecs
vm.dirty_ratio = 20
vm.dirty_background_ratio = 10
vm.dirty_expire_centisecs = 3000
```

기본값은 전체 메모리의 20%까지 dirty를 허용하고, 10%를 넘으면 백그라운드 writeback을 시작하며, 30초가 지난 dirty 페이지는 만료로 간주합니다. 메모리가 큰 서버에서는 이 비율이 절대량으로 매우 커서, 한꺼번에 쓰면 writeback 폭풍과 지연 스파이크가 생깁니다. 데이터베이스 서버는 `dirty_ratio`를 낮추거나 `vm.dirty_bytes`로 절대량을 제한하기도 합니다.

### write는 durable이 아니다

`write()`가 성공해도 데이터는 페이지 캐시에만 있을 수 있습니다. 전원이 나가면 사라집니다. 디스크에 확실히 쓰려면 다음 중 하나가 필요합니다.

| 호출 | 보장 |
|---|---|
| `write()` | 커널 버퍼에 복사됨. 디스크 도달 보장 없음 |
| `fsync(fd)` | 파일 데이터와 필요한 메타데이터를 장치까지 flush |
| `fdatasync(fd)` | 데이터와 크기 등 검색에 필요한 메타데이터만 flush (mtime 등 생략) |
| `sync()` / `syncfs(fd)` | 시스템 전체 / 해당 파일 시스템의 dirty 페이지 flush |
| `O_DIRECT` | 페이지 캐시를 우회해 장치로 직접 I/O (정렬 제약) |
| `msync(addr)` | `mmap`한 영역의 수정을 파일에 반영 |

`fsync`는 장치의 휘발성 캐시까지 flush하도록 요청합니다. 디스크가 캐시를 가지고 거짓으로 "다 썼다"고 응답하면 fsync의 보장이 깨집니다. 그래서 서버용 디스크는 전원이 나가도 캐시를 유지하는 부품을 쓰거나, 쓰기 캐시를 끄도록 설정합니다.

### rename 후 디렉터리 fsync

파일을 새로 만들고 `fsync(fd)`한 뒤 `rename`했다고 합시다. 파일 내용은 디스크에 있지만, **디렉터리 항목의 변경**은 아직 캐시에 있을 수 있습니다. 전원이 나가면 새 이름이 사라지거나, 이전 이름이 남거나, 둘 다 없을 수 있습니다. 그래서 내구성이 중요한 교체는 디렉터리도 fsync해야 합니다.

```c
int fd = open("/etc/app/config", O_WRONLY | O_CREAT | O_TRUNC, 0644);
write(fd, buf, len);
fsync(fd);
close(fd);
rename("/etc/app/config.tmp", "/etc/app/config");

int dirfd = open("/etc/app", O_RDONLY | O_DIRECTORY);
fsync(dirfd);      /* 디렉터리 항목 변경을 durable 하게 */
close(dirfd);
```

`fsync`는 느립니다. SSD에서도 수백 마이크로초, 부하가 걸리면 수 밀리초입니다. 데이터베이스가 커밋마다 fsync를 하면서도 처리량을 내는 것은 여러 트랜잭션을 모아 한 번에 fsync하는 **그룹 커밋(group commit)** 덕분입니다. 이 주제는 다음 강의에서 저널링과 함께 더 깊게 봅니다.

## 핵심 개념 6: 권한

파일의 권한은 inode의 모드에 9비트(소유자·그룹·기타 각각 읽기·쓰기·실행)로 저장되고, 여기에 특수 비트 3개가 붙습니다.

```text
-rwxr-x---  1 app deploy 4096 ... /usr/local/bin/deploy
 │└┬┘└┬┘└┬┘
 │ │  │  └─ 기타(other): ---
 │ │  └──── 그룹(group): r-x
 │ └─────── 소유자(user): rwx
 └───────── 파일 종류(- 일반, d 디렉터리, l 심볼릭 링크)
```

8진수로는 `0750`처럼 씁니다. `umask`는 새 파일에서 뺄 비트를 정합니다. 기본 `022`면 디렉터리는 `777 & ~022 = 755`, 파일은 보통 `666 & ~022 = 644`가 됩니다.

| 특수 비트 | 8진수 | 의미 |
|---|---|---|
| setuid | 4000 | 실행 시 파일 소유자 권한으로 실행 (`passwd` 등) |
| setgid | 2000 | 파일은 그룹 권한으로 실행, 디렉터리는 새 파일의 그룹을 상속 |
| sticky | 1000 | 디렉터리에서 자기 파일만 삭제 가능 (`/tmp`의 `1777`) |

권한 검사는 **소유자 → 그룹 → 기타** 순서로 한 번만 적용됩니다. 소유자이면서 그룹에도 속해 있어도 소유자 비트만 봅니다. 그래서 `0640` 파일의 소유자가 그룹 쓰기 권한을 기대하면 안 됩니다.

디렉터리 권한은 파일과 의미가 다릅니다.

- `r`: 이름 목록을 읽을 수 있다 (`ls`)
- `x`: 통과할 수 있다. 이 권한이 없으면 안의 파일을 열 수 없다
- `w`: 항목을 만들고 지울 수 있다. 파일 자체의 쓰기 권한과 무관하다

`/tmp`가 `1777`인 이유가 여기 있습니다. 누구나 만들 수 있지만 sticky 비트 덕분에 남의 파일은 지울 수 없습니다. 파일을 지우는 권한은 파일이 아니라 **디렉터리**에 달려 있다는 점이 자주 혼동됩니다.

root는 대부분의 권한 검사를 우회하지만(`CAP_DAC_OVERRIDE`), 실행 권한은 예외입니다. 어떤 파일에도 `x` 비트가 하나도 없으면 root도 실행할 수 없습니다. 컨테이너의 root는 호스트 root와 같은 uid 0이지만, 사용자 네임스페이스로 매핑되면 호스트에서는 다른 uid로 보입니다.

> [!TIP]
> `ls -l`이 보여 주는 권한은 시작점일 뿐입니다. ACL(`getfacl`), SELinux/AppArmor 레이블, 파일 속성(`chattr +i`), 마운트 옵션(`noexec`, `nosuid`, `ro`)이 추가로 적용됩니다. "권한이 있는데 안 된다"면 이 층들을 확인합니다.

## 실무에서는

**디스크가 남는데 안 써진다면 `df -i`를 먼저 봅니다.** inode 고갈은 작은 파일이 많은 서비스에서 흔합니다. 세션·캐시 디렉터리의 파일 수를 제한하고, 가능하면 XFS나 동적 inode를 쓰는 파일 시스템을 고릅니다.

**지운 파일이 공간을 잡고 있으면 `lsof +L1`을 봅니다.** 링크 수 0인 열린 파일 목록입니다. 로그 로테이션 설정을 고치거나 프로세스에 재오픈 신호를 보냅니다. 컨테이너에서는 `docker exec`로 들어가 같은 방법으로 확인합니다.

**내구성이 필요한 쓰기에는 순서를 지킵니다.** 임시 파일에 쓰고 → `fsync` → `rename` → 디렉터리 `fsync`. 이 순서를 지키지 않으면 전원 장애 후 0바이트 파일이나 사라진 파일을 만날 수 있습니다. `ext4`의 `auto_da_alloc`은 rename 시 데이터를 먼저 쓰는 휴리스틱이지만, 보장이 아니라 완화입니다.

**캐시와 내구성을 구분합니다.** `write` 성공은 "커널이 받았다"일 뿐입니다. 백업·결제·감사 로그처럼 유실이 안 되는 데이터는 fsync 지점을 명시하고, 그 지연을 지표로 수집합니다. 반대로 캐시 파일은 fsync에 돈을 쓰지 않습니다.

**overlayfs의 copy-up을 의식합니다.** 컨테이너에서 큰 파일을 조금 수정하면 전체가 상위층으로 복사되어 디스크와 시간이 듭니다. 데이터는 볼륨에 두고, 이미지 층은 읽기 전용으로 유지합니다.

**NFS에서는 로컬 캐시를 믿지 않습니다.** 여러 클라이언트가 같은 파일을 쓰면 캐시 일관성과 잠금이 문제가 됩니다. `fsync`와 `O_DIRECT`의 동작도 로컬과 다를 수 있으므로, 공유 파일 시스템 위에 데이터베이스를 두는 것은 신중해야 합니다.

**마운트 옵션을 검토합니다.** `noatime`은 접근 시각 갱신을 없애 쓰기와 메타데이터 부하를 줄입니다. `noexec`, `nosuid`, `nodev`는 업로드 디렉터리나 임시 볼륨의 공격면을 줄입니다. 컨테이너 보안 설정과도 연결됩니다.

## 정리

- 파일의 내용과 메타데이터는 inode에, 이름은 디렉터리 항목에 있습니다. inode 번호가 파일의 정체이고, 이름은 그 위의 연결입니다.
- `unlink`는 이름을 지웁니다. 링크 수가 0이 되고 열린 fd도 없을 때 inode와 블록이 해제되므로, 지운 파일도 공간을 잡을 수 있습니다.
- 하드 링크는 같은 inode를, 심볼릭 링크는 경로 문자열을 담은 별도 inode를 씁니다. 후자는 다른 파일 시스템도 가리키고 깨질 수 있습니다.
- VFS는 superblock·inode·dentry·file 네 객체로 여러 파일 시스템을 같은 인터페이스로 다룹니다. overlayfs는 copy-up으로 컨테이너 이미지를 합성합니다.
- `write`는 페이지 캐시에만 반영될 수 있고, `fsync`가 데이터와 메타데이터를 장치까지 밀어냅니다. rename의 내구성에는 디렉터리 fsync가 필요합니다.
- 권한은 소유자→그룹→기타 순으로 검사하고, 디렉터리의 `x`는 통과, `w`는 항목 생성·삭제 권한입니다. sticky·setgid는 디렉터리 동작을 바꿉니다.

## 다음 강의 예고

다음 강의 [저널링·CoW·SSD](/courses/cs-os/03-memory-storage/06-journaling-ssd)에서는 전원이 나가는 순간에도 파일 시스템이 일관성을 유지하는 방법을 봅니다. 저널링이 메타데이터를 두 번 쓰는 이유, CoW 파일 시스템이 스냅샷을 공짜에 가깝게 만드는 원리, fsync가 실제로 어디까지 보장하는지, 그리고 SSD 내부의 FTL·가비지 컬렉션·웨어 레벨링·TRIM이 쓰기 성능과 수명을 어떻게 좌우하는지 다룹니다.

## 더 읽을거리

- 리눅스 매뉴얼, inode(7): https://man7.org/linux/man-pages/man7/inode.7.html
- 리눅스 매뉴얼, fsync(2): https://man7.org/linux/man-pages/man2/fsync.2.html
- 리눅스 커널 문서, ext4 파일 시스템: https://docs.kernel.org/filesystems/ext4/
- Dan Luu, Files are hard: https://danluu.com/file-consistency/
- 리눅스 매뉴얼, path_resolution(7): https://man7.org/linux/man-pages/man7/path_resolution.7.html
