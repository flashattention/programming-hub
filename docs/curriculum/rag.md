# RAG 코스 — 청킹부터 벡터 DB 원리, GraphRAG, 실전 프로젝트까지

- **course slug**: `rag` · **런타임**: Python 3.14 (numpy, faiss, hnswlib, chromadb, qdrant-client(로컬 모드), lancedb, sqlite-vec, bm25s, kuzu, networkx 등) · **IDE**: 있음
- **대상**: Python 기초를 아는 사람. 끝나면 RAG 시스템을 설계·구현·평가·운영할 수 있고, 벡터 인덱스가 내부에서 어떻게 동작하는지 설명할 수 있다.
- **설계 원칙**: "직접 만들어 본 뒤 라이브러리를 쓴다." kNN → IVF/PQ → HNSW를 numpy로 구현한 다음 FAISS·Qdrant 등을 쓴다. 프레임워크(LangChain/LlamaIndex)는 개념 연결만 하고, 본문은 프레임워크 없이 원리를 드러낸다.
- **LLM/임베딩**: `hublab.llm`, `hublab.embed` 사용. API 키가 없으면 결정적 Mock/로컬 임베딩으로 실행되고, 키가 있으면 실제 모델을 호출한다. 과제 채점은 Mock에서 통과해야 한다.
- **레슨 수**: 41

## 01-foundations — RAG 기초
- `01-what-is-rag` RAG란 무엇인가 — LLM의 한계(지식 단절·환각·사내 데이터), 검색 증강의 아이디어, 대표 사용처
- `02-rag-vs-alternatives` RAG vs 파인튜닝 vs 긴 컨텍스트 — 각각의 비용·정확도·신선도, 판단 기준, 조합
- `03-naive-rag-from-scratch` 가장 단순한 RAG 직접 만들기 — 문서 → 청크 → 임베딩 → 코사인 유사도 → 프롬프트 → 답변 (numpy만으로)
- `04-pipeline-anatomy` RAG 파이프라인 해부 — 인덱싱 경로와 질의 경로, 단계별 실패 유형, 개선 지렛대 지도

## 02-documents-chunking — 문서 처리와 청킹
- `01-document-loading` 문서 로딩과 파싱 — 텍스트·HTML·PDF·표·스캔 문서, 레이아웃 인식 파싱, 파싱 품질이 전부를 좌우한다
- `02-chunking-basics` 청킹이란 무엇인가 — 왜 자르는가, 고정 크기·겹침, 재귀 문자 분할, 토큰 기준 분할, 크기 선택
- `03-structure-semantic-chunking` 구조·의미 기반 청킹 — 마크다운/헤더 기반, 문장 경계, 의미적 청킹(임베딩 거리)
- `04-advanced-chunking` 고급 청킹 전략 — 부모-자식(small-to-big), 문장 윈도, 명제 단위, late chunking, contextual retrieval
- `05-metadata-korean` 메타데이터와 한국어 처리 — 메타데이터 설계·필터, 중복 제거, 한국어 토큰·문장 분리 주의점

## 03-embeddings — 임베딩
- `01-embedding-principles` 임베딩의 원리 — 벡터 공간, 대조 학습, bi-encoder, 질의/문서 비대칭
- `02-similarity-dimensions` 유사도와 차원 — 코사인·내적·L2, 정규화, 차원의 저주, Matryoshka 임베딩, 벡터 양자화(float→int8→binary)
- `03-choosing-models` 임베딩 모델 고르기 — MTEB 읽는 법, 다국어·한국어 모델, API vs 로컬, 도메인 적합성 검증, 파인튜닝 개요
- `04-sparse-multivector` 희소·다중 벡터 표현 — BM25/SPLADE, ColBERT late interaction, 멀티모달 임베딩

## 04-vector-search-internals — 벡터 검색의 원리
- `01-knn-and-ann` 정확 검색과 근사 검색 — 브루트포스 kNN, 왜 ANN인가, recall·지연·메모리 삼각형
- `02-ivf-pq` IVF와 Product Quantization 직접 구현 — k-means 클러스터링, nprobe, PQ 코드북, 비대칭 거리 계산
- `03-hnsw` HNSW 직접 구현 — 작은 세계 그래프, 계층 구조, M·efConstruction·efSearch
- `04-diskann-quantization-filtering` DiskANN·양자화·필터 검색 — 디스크 기반 인덱스, SQ/BQ와 리스코어링, 사전/사후 필터링 문제
- `05-benchmarking-tuning` 벤치마크와 튜닝 — recall@k 측정, 파라미터 스윕, ann-benchmarks 읽는 법

## 05-vector-databases — 벡터 데이터베이스
- `01-landscape` 벡터 DB 지형도 — 라이브러리(FAISS) vs 전용 DB(Qdrant·Milvus·Weaviate·Pinecone) vs 확장(pgvector·Elasticsearch/OpenSearch) vs 임베디드(Chroma·LanceDB·sqlite-vec), 선택 기준
- `02-faiss-hnswlib` FAISS와 hnswlib 실습 — 인덱스 팩토리, 학습·추가·검색, 저장
- `03-chroma-qdrant-lancedb` Chroma·Qdrant·LanceDB 실습 — 컬렉션·페이로드 필터·하이브리드 질의, 같은 과제를 세 DB로
- `04-postgres-pgvector` Postgres와 pgvector — SQL과 벡터의 결합, HNSW/IVFFlat 인덱스, 하이브리드 쿼리 (샌드박스에서는 sqlite-vec로 실습)
- `05-operating-vector-db` 벡터 DB 운영 — 인덱싱 파이프라인, 증분 업데이트·삭제, 멀티테넌시, 샤딩·복제, 비용 산정

## 06-retrieval-quality — 검색 품질 높이기
- `01-bm25-hybrid` BM25와 하이브리드 검색 — 역색인, BM25 직접 구현, RRF·가중 융합
- `02-reranking` 리랭킹 — cross-encoder, 2단계 검색, LLM 리랭커, 비용 대비 효과
- `03-query-transformation` 쿼리 변환 — 재작성, HyDE, 멀티 쿼리, 질문 분해, 라우팅
- `04-context-construction` 컨텍스트 구성 — 순서·중복 제거·압축, lost in the middle, 인용 표기
- `05-grounded-generation` 근거 기반 생성 — 프롬프트 설계, 인용 강제, "모르겠다" 처리, 환각 억제

## 07-graph — 그래프 DB와 GraphRAG
- `01-graph-db-basics` 그래프 DB 기초 — 속성 그래프 모델, Cypher 질의, Neo4j·Kuzu·Memgraph, 그래프가 유리한 질문
- `02-building-knowledge-graphs` 지식 그래프 구축 — LLM으로 엔티티·관계 추출, 스키마 설계, 엔티티 해석
- `03-graphrag` GraphRAG — 커뮤니티 탐지·요약, global/local 검색, Microsoft GraphRAG·LightRAG 계열 비교
- `04-hybrid-graph-vector` 그래프 + 벡터 하이브리드 — 벡터로 진입 → 그래프 확장, text-to-Cypher, 언제 과한가

## 08-evaluation-operations — 평가와 운영
- `01-retrieval-evaluation` 검색 평가 — 골든셋 만들기, recall@k·MRR·nDCG, 합성 질문 생성
- `02-generation-evaluation` 생성 평가 — 충실도·답변 관련성·컨텍스트 정밀도, LLM-as-judge, RAGAS 계열 지표의 원리
- `03-observability-security` 관측·비용·보안 — 트레이싱, 캐싱, 권한 기반 필터(문서 ACL), 간접 프롬프트 인젝션
- `04-production-architecture` 프로덕션 아키텍처 — 인덱싱 파이프라인, 신선도, 버전 관리, 장애 모드, 스케일링

## 09-agentic-trends-projects — Agentic RAG·트렌드·프로젝트
- `01-agentic-rag` Agentic RAG — 검색을 도구로, 반복 검색, self-RAG·CRAG, 검색 여부 판단
- `02-multimodal-rag` 멀티모달·문서 비전 RAG — 표·이미지·PDF 페이지 임베딩(ColPali 계열), 비전 LLM 활용
- `03-rag-trends` 최신 트렌드 — 긴 컨텍스트·컨텍스트 캐싱과 RAG의 관계, 컨텍스트 엔지니어링, 에이전트 메모리, MCP 기반 검색, 에이전트 검색(agentic search) vs 벡터 검색
- `04-project-docs-qa` 프로젝트 1: 사내 문서 Q&A 봇 — 파싱·청킹·하이브리드 검색·리랭킹·인용·평가까지
- `05-project-graph-research` 프로젝트 2: GraphRAG 리서치 어시스턴트 — 지식 그래프 구축 + 벡터 검색 + 에이전트 루프
