# CS 기본기 코스 (6종) — 이론 + 퀴즈 (IDE 없음)

공통 원칙
- 코드 실행 환경 없이 **글·도표(mermaid)·표·짧은 코드 조각(읽기용)·퀴즈**로 가르친다. 레슨마다 퀴즈 6~8문항(일반 코스보다 많다).
- "면접 답변용 암기"가 아니라 **왜 그렇게 설계됐는지**를 설명한다. 각 레슨은 현업에서 이 지식이 쓰이는 장면(장애 사례, 성능 문제, 설계 결정)으로 시작한다.
- 각 코스 마지막 레슨은 최신 트렌드. 다른 코스와 적극 링크한다(예: 네트워크 ↔ FDE 배포, DB ↔ RAG 벡터 DB, OS ↔ Python/Rust 동시성).
- 코스당 18레슨, 모듈 3~4개.

---

## cs-network — 컴퓨터 네트워크
### 01-foundations — 기초와 하위 계층
- `01-big-picture` 네트워크 큰 그림 — 계층 모델(OSI·TCP/IP), 캡슐화, 패킷 교환, 지연·처리량
- `02-link-layer` 링크 계층 — 이더넷, MAC 주소, 스위치, ARP, VLAN, Wi-Fi
- `03-ip-addressing` IP와 주소 체계 — IPv4, 서브넷·CIDR, 라우팅 테이블, 최장 접두사 일치
- `04-nat-dhcp-icmp-ipv6` NAT·DHCP·ICMP·IPv6 — 사설 주소, 주소 할당, ping/traceroute의 원리, IPv6 전환
- `05-routing-bgp` 라우팅과 인터넷 구조 — 거리 벡터·링크 상태, OSPF, AS와 BGP, 대형 장애 사례
### 02-transport — 전송 계층
- `01-udp-tcp-basics` UDP와 TCP 기초 — 포트·소켓, 3-way/4-way 핸드셰이크, 신뢰 전송(순서·재전송)
- `02-flow-congestion-control` 흐름 제어와 혼잡 제어 — 슬라이딩 윈도, 슬로 스타트, CUBIC, BBR
- `03-sockets-io-models` 소켓과 I/O 모델 — 블로킹/논블로킹, select/epoll/kqueue, C10K, 커넥션 풀·keep-alive
### 03-application — 응용 계층
- `01-dns` DNS — 계층 구조, 재귀/반복 질의, 레코드 종류, 캐싱·TTL, DNS 장애
- `02-http1` HTTP/1.1 — 메시지 구조, 메서드·상태 코드, 캐싱, 쿠키, 지속 연결
- `03-http2-http3-quic` HTTP/2·HTTP/3·QUIC — 멀티플렉싱, HOL 블로킹, QUIC의 설계, 0-RTT
- `04-tls-pki` TLS와 PKI — 대칭/비대칭 암호, TLS 1.3 핸드셰이크, 인증서 체인, mTLS
- `05-web-security` 웹 보안과 인증 — 동일 출처 정책·CORS, XSS/CSRF, 쿠키 속성, OAuth 2.0/OIDC 개요
- `06-realtime-rpc` 실시간 통신과 RPC — WebSocket, SSE, gRPC, WebRTC, LLM 스트리밍이 쓰는 것
### 04-infrastructure-trends — 인프라와 트렌드
- `01-load-balancing-cdn` 로드 밸런서·프록시·CDN — L4/L7, 리버스 프록시, 헬스 체크, 엣지 캐싱, Anycast
- `02-cloud-networking` 클라우드 네트워킹 — VPC, 서브넷, 보안 그룹, NAT 게이트웨이, 프라이빗 링크, 서비스 메시
- `03-troubleshooting` 진단과 "URL을 입력하면 일어나는 일" — ping·traceroute·dig·curl·tcpdump·Wireshark, 계층별 디버깅 절차
- `04-network-trends` 최신 트렌드 — HTTP/3 보급, eBPF 네트워킹, 제로 트러스트, 포스트 양자 TLS, AI 워크로드 네트워크

---

## cs-os — 운영체제
### 01-processes — 프로세스와 CPU
- `01-big-picture` 운영체제 큰 그림 — 추상화·자원 관리·격리, 커널/유저 모드, 커널 구조
- `02-syscalls-interrupts` 시스템 콜과 인터럽트 — 트랩, 인터럽트 처리, 컨텍스트 스위치 비용
- `03-processes` 프로세스 — 주소 공간, PCB, fork/exec/wait, 상태 전이, 좀비·고아
- `04-threads` 스레드 — 커널/유저 스레드, 스레드 풀, 그린 스레드·코루틴(→ Python asyncio, Rust tokio)
- `05-scheduling` CPU 스케줄링 — FCFS/SJF/RR/MLFQ, 리눅스 CFS → EEVDF, 실시간, 멀티코어
### 02-concurrency — 동시성
- `01-race-conditions-locks` 경쟁 조건과 락 — 임계 구역, 원자성, 스핀락·뮤텍스, futex
- `02-semaphores-monitors` 세마포어·모니터·조건 변수 — 생산자-소비자, 독자-저자, 식사하는 철학자
- `03-deadlock` 교착 상태 — 네 가지 조건, 예방·회피·탐지, 라이브락·기아, 실무 대응
- `04-lock-free-memory-models` 락 프리와 메모리 모델 — CAS, ABA 문제, 메모리 순서, RCU 개요
### 03-memory-storage — 메모리와 저장장치
- `01-address-space` 메모리 관리 기초 — 주소 공간 레이아웃, 세그멘테이션, 단편화
- `02-paging-tlb` 페이징과 TLB — 다단계 페이지 테이블, TLB, 대형 페이지
- `03-virtual-memory` 가상 메모리 — 요구 페이징, 페이지 교체(LRU·Clock), 스래싱, 스왑, OOM killer
- `04-allocators` 메모리 할당기 — malloc 내부(빈·아레나), 버디·슬랩, jemalloc/tcmalloc, 메모리 누수
- `05-file-systems` 파일 시스템 — inode, 디렉터리, 하드/심볼릭 링크, 페이지 캐시, fsync
- `06-journaling-ssd` 저널링·CoW·SSD — 충돌 일관성, ext4/XFS/Btrfs/ZFS, 플래시 특성과 FTL
### 04-io-virtualization-trends — I/O·가상화·트렌드
- `01-io-models` I/O와 비동기 I/O — 디바이스 드라이버, 블록 계층, epoll, io_uring, 제로 카피
- `02-ipc-signals` IPC와 시그널 — 파이프, 소켓, 공유 메모리, 시그널 처리의 함정
- `03-virtualization-containers` 가상화와 컨테이너 — 하이퍼바이저, 네임스페이스·cgroup, Docker의 실체, 마이크로VM·gVisor
- `04-os-trends` 최신 트렌드 — eBPF, sched_ext, 커널 속 Rust, 기밀 컴퓨팅, AI 워크로드와 OS

---

## cs-ds — 자료구조
### 01-linear — 선형 구조
- `01-complexity` 복잡도 분석 — 빅오·세타·오메가, 분할 상환 분석, 공간 복잡도, 실제 성능과의 차이
- `02-arrays-dynamic-arrays` 배열과 동적 배열 — 연속 메모리, 캐시 지역성, 성장 전략, 언어별 구현(list/Vec/ArrayList)
- `03-linked-lists` 연결 리스트 — 단일/이중/원형, 배열과의 비교, 왜 실무에서 드문가, LRU 캐시
- `04-stacks-queues-deques` 스택·큐·덱 — 구현 방법, 원형 버퍼, 단조 스택/큐, 호출 스택
- `05-hash-tables` 해시 테이블 — 해시 함수, 체이닝·개방 주소법, 로드 팩터·리해싱, Swiss Table, 해시 공격
### 02-trees — 트리
- `01-trees-bst` 트리와 이진 탐색 트리 — 순회, 삽입·삭제, 편향 문제
- `02-balanced-trees` 균형 트리 — AVL, 레드-블랙, 회전, 언어 표준 라이브러리의 선택
- `03-heaps-priority-queues` 힙과 우선순위 큐 — 이진 힙, heapify, d-ary·피보나치 힙 개요, top-k
- `04-b-trees` B-트리와 B+트리 — 디스크 친화 설계, 분할·병합, DB 인덱스(→ CS DB)
- `05-tries-suffix` 트라이와 문자열 구조 — 트라이, 압축 트라이(radix), 접미사 배열 개요, 자동 완성
- `06-segment-fenwick` 세그먼트 트리와 펜윅 트리 — 구간 질의, 지연 전파, 사용처
### 03-graphs-advanced — 그래프와 고급 구조
- `01-graph-representations` 그래프 표현과 순회 — 인접 리스트/행렬/CSR, BFS·DFS(→ CS 알고리즘)
- `02-union-find` 유니온 파인드 — 경로 압축, 랭크, 아커만 역함수, 연결성 문제
- `03-skip-lists-lsm` 스킵 리스트와 LSM 트리 — 확률적 균형, memtable·SSTable·컴팩션, Redis·RocksDB
- `04-probabilistic` 확률적 자료구조 — 블룸 필터, Count-Min Sketch, HyperLogLog, 정확도와 메모리의 교환
- `05-persistent-concurrent` 영속·동시성 자료구조 — 불변 구조와 구조 공유(HAMT), 락 프리 큐, 동시성 해시 맵
### 04-practice-trends — 실전과 트렌드
- `01-choosing-structures` 자료구조 고르기 — 요구사항 → 구조 결정 트리, 언어별 표준 컨테이너 내부, 캐시 친화 설계
- `02-ds-trends` 최신 트렌드 — 벡터 인덱스(HNSW, → RAG), 학습된 인덱스, 컬럼나 포맷(Arrow), 간결 자료구조

---

## cs-algo — 알고리즘
### 01-foundations — 기초
- `01-thinking-correctness` 알고리즘 사고와 정확성 — 문제 모델링, 루프 불변식, 귀납 증명, 복잡도 복습
- `02-sorting-basic` 정렬 1 — 선택·삽입·버블, 안정성, 제자리 정렬, 거의 정렬된 데이터
- `03-sorting-advanced` 정렬 2 — 병합·퀵·힙 정렬, 비교 정렬 하한, 계수·기수 정렬, Timsort·pdqsort
- `04-binary-search` 이진 탐색 — 경계 찾기, 매개변수 탐색, 흔한 버그
- `05-recursion-divide-conquer` 재귀와 분할 정복 — 점화식, 마스터 정리, 카라츠바, 가장 가까운 점 쌍
### 02-design-paradigms — 설계 패러다임
- `01-greedy` 그리디 — 교환 논법, 활동 선택, 허프만 코딩, 그리디가 틀리는 경우
- `02-dp-basics` 동적 계획법 1 — 최적 부분 구조, 메모이제이션 vs 타뷸레이션, 상태 설계
- `03-dp-advanced` 동적 계획법 2 — 배낭, LCS·편집 거리, 구간 DP, 비트마스크 DP, 공간 최적화
- `04-backtracking` 백트래킹과 분기 한정 — 상태 공간 트리, 가지치기, N-퀸, 순열·조합 생성
- `05-two-pointers-patterns` 투 포인터·슬라이딩 윈도·누적 합 — 선형 시간 기법 모음, 단조 스택
### 03-graphs-strings — 그래프와 문자열
- `01-graph-traversal` 그래프 탐색 — BFS·DFS, 위상 정렬, 사이클 탐지, 강한 연결 요소
- `02-shortest-paths` 최단 경로 — 다익스트라, 벨만-포드, 플로이드-워셜, A*
- `03-mst` 최소 신장 트리 — 크루스칼, 프림, 컷 속성
- `04-network-flow` 네트워크 플로와 매칭 — 최대 유량-최소 컷, 에드몬드-카프, 이분 매칭, 모델링 예
- `05-string-algorithms` 문자열 알고리즘 — KMP, 라빈-카프, Z 알고리즘, 아호-코라식 개요
### 04-theory-practice — 이론과 실전
- `01-math-bits` 수학과 비트 — 유클리드 호제법, 모듈러 연산, 빠른 거듭제곱, 소수 판정, 비트 조작
- `02-np-approximation-randomized` NP-완전성·근사·랜덤 알고리즘 — P vs NP, 환원, 근사 비율, 몬테카를로·라스베이거스
- `03-interviews-trends` 코딩 인터뷰 전략과 최신 트렌드 — 문제 접근 절차, 패턴 인식, 스트리밍·외부 메모리 알고리즘, 근사 최근접 탐색, AI 시대에 알고리즘 역량이 쓰이는 곳

---

## cs-db — 데이터베이스
### 01-relational — 관계형 기초
- `01-big-picture` 데이터베이스 큰 그림 — 왜 파일이 아닌 DB인가, DBMS 구조, 제품 지도(2026)
- `02-relational-sql` 관계 모델과 SQL 핵심 — 관계·키·제약, SELECT 실행 순서, NULL 3값 논리
- `03-joins-aggregation-windows` 조인·집계·윈도 — 조인 종류, GROUP BY, 서브쿼리 vs 조인, 윈도 함수
- `04-modeling-normalization` 모델링과 정규화 — ER 모델, 1NF~BCNF, 반정규화 판단, 스키마 진화
### 02-internals — 내부 구조
- `01-storage` 저장 구조 — 페이지·슬롯, 힙 파일, 버퍼 풀, 행 저장 vs 열 저장
- `02-indexes` 인덱스 — B+트리, 해시, 복합·커버링·부분 인덱스, 인덱스가 안 타는 이유
- `03-query-processing` 쿼리 처리와 옵티마이저 — 조인 알고리즘(NLJ·해시·머지), 비용 기반 최적화, 통계, EXPLAIN 읽기
- `04-transactions-acid` 트랜잭션과 ACID — 원자성·일관성·격리·지속성의 실제 의미
- `05-isolation-levels` 격리 수준과 이상 현상 — dirty/non-repeatable/phantom read, write skew, 스냅샷 격리, 직렬화 가능
- `06-concurrency-control` 동시성 제어 — 2PL, 데드락, MVCC(Postgres vs MySQL), 낙관적 제어
- `07-recovery` 복구 — WAL, 체크포인트, ARIES 개요, 백업·PITR
### 03-distributed — 분산 데이터
- `01-replication` 복제 — 리더-팔로워, 동기/비동기, 복제 지연, 장애 조치, 다중 리더·리더리스
- `02-partitioning-sharding` 파티셔닝과 샤딩 — 범위/해시, 리밸런싱, 핫스팟, 글로벌 인덱스
- `03-distributed-transactions-consensus` 분산 트랜잭션과 합의 — 2PC, Raft/Paxos 직관, CAP·PACELC, 일관성 모델
### 04-beyond-relational — 관계형 너머와 트렌드
- `01-nosql` NoSQL — 키-값·문서·와이드 컬럼·그래프, 데이터 모델과 접근 패턴으로 고르기
- `02-olap-lakehouse` OLAP와 레이크하우스 — 컬럼나 저장·벡터화 실행, 데이터 웨어하우스, Parquet·Iceberg, DuckDB
- `03-cache-search` 캐시와 검색 엔진 — Redis 자료구조, 캐시 전략과 무효화, 역색인·Elasticsearch
- `04-db-trends` 최신 트렌드 — 분산 SQL(NewSQL), 서버리스 Postgres, 벡터 검색(→ RAG), HTAP, AI 에이전트와 데이터베이스

---

## cs-arch — 컴퓨터 구조
### 01-data-logic — 데이터와 논리
- `01-big-picture` 컴퓨터 큰 그림 — 폰 노이만 구조, 추상화 계층(트랜지스터 → 앱), 무어의 법칙 이후
- `02-integers` 정수 표현 — 2진수·16진수, 2의 보수, 오버플로, 엔디언, 비트 연산
- `03-floating-point` 부동소수점 — IEEE 754, 정밀도·반올림, 0.1+0.2, NaN·Inf, 금융 계산
- `04-logic-gates` 논리 게이트와 조합 회로 — 불 대수, 가산기, 멀티플렉서, ALU
- `05-sequential-circuits` 순차 회로와 메모리 소자 — 래치·플립플롭, 클록, 레지스터, 상태 기계
### 02-cpu — 프로세서
- `01-isa` 명령어 집합 구조 — ISA란, x86-64·ARM64·RISC-V, RISC vs CISC, 명령어 인코딩
- `02-assembly-calling-conventions` 어셈블리와 호출 규약 — 레지스터, 스택 프레임, 함수 호출, 버퍼 오버플로
- `03-datapath-control` CPU 데이터패스 — 인출-해독-실행, 단일/다중 사이클, 제어 신호
- `04-pipelining` 파이프라이닝 — 5단계 파이프라인, 해저드, 포워딩, 스톨
- `05-ooo-branch-prediction` 분기 예측과 비순차 실행 — 슈퍼스칼라, 레지스터 리네이밍, 추측 실행, Spectre/Meltdown
### 03-memory-io — 메모리와 I/O
- `01-caches` 캐시 메모리 — 지역성, 직접 사상·연관, 교체 정책, 캐시 미스가 코드에 미치는 영향
- `02-memory-hierarchy` 메모리 계층과 가상 메모리 하드웨어 — DRAM, MMU·TLB, NUMA (→ CS OS)
- `03-storage-devices` 저장 장치 — HDD, SSD(NAND·웨어 레벨링), NVMe, 지연 시간 감각("Latency numbers")
- `04-io-buses-interrupts` I/O·버스·인터럽트 — PCIe, DMA, 인터럽트 vs 폴링
### 04-parallel-performance-trends — 병렬·성능·트렌드
- `01-multicore-coherence` 멀티코어와 캐시 일관성 — MESI, 거짓 공유, 메모리 순서 모델
- `02-simd-gpu-accelerators` SIMD·GPU·가속기 — 벡터 명령어, GPU 구조, 왜 딥러닝은 GPU인가, TPU·NPU
- `03-performance-compilation` 성능 측정과 컴파일·링킹 — 암달의 법칙, 벤치마킹, 컴파일 단계, 정적/동적 링킹, 로더
- `04-arch-trends` 최신 트렌드 — Apple Silicon·ARM 서버, RISC-V, AI 가속기 경쟁, CXL·칩렛·3D 적층, 전력이 한계인 시대
