# NLP 코스 — 텍스트 전처리부터 트랜스포머, LLM 시대까지

- **course slug**: `nlp` · **런타임**: Python 3.14 (numpy, scikit-learn, PyTorch CPU, tokenizers) · **IDE**: 있음
- **대상**: Python 기초와 고등학교 수준 수학을 아는 사람. 끝나면 고전 NLP와 트랜스포머를 직접 구현해 본 경험을 바탕으로 최신 LLM 기술을 원리부터 이해한다.
- **설계 원칙**: 역사 순서 = 이해 순서. 세기(count) → 분산 표현 → 순환 신경망 → 어텐션 → 트랜스포머 → 사전학습 → LLM. 핵심 알고리즘(BPE, word2vec, 역전파, self-attention, 미니 GPT, LoRA)은 직접 구현한다. 샌드박스는 CPU·오프라인이므로 작은 데이터·작은 모델로 몇 초 안에 끝나게 설계하고, 사전학습 모델이 필요한 부분은 코드 읽기 + 개념으로 다룬다.
- **레슨 수**: 38

## 01-text-and-language — 텍스트와 언어
- `01-what-is-nlp` NLP란 무엇인가 — 과제 지도, 규칙 → 통계 → 신경망 → LLM의 역사, 왜 언어가 어려운가
- `02-text-preprocessing` 텍스트 전처리 — 유니코드·정규화(NFC/NFKC), 정규 표현식, 정제, 문장 분리
- `03-tokenization` 토큰화 — 단어·문자·형태소, 한국어의 특수성(교착어, 띄어쓰기), 형태소 분석기 개요
- `04-subword-tokenization` 서브워드 토큰화 — BPE 직접 구현, WordPiece·Unigram(SentencePiece), LLM 토크나이저 읽는 법

## 02-classical-nlp — 고전 NLP
- `01-bow-tfidf` Bag of Words와 TF-IDF — 희소 벡터, 가중치의 직관, 코사인 유사도, 직접 구현
- `02-ngram-language-models` n-gram 언어 모델 — 연쇄 법칙, 스무딩, 퍼플렉시티, 텍스트 생성
- `03-text-classification` 텍스트 분류 — 나이브 베이즈, 로지스틱 회귀, 특성 설계, 평가 지표(정밀도·재현율·F1)
- `04-sequence-labeling` 시퀀스 라벨링 — 품사 태깅·개체명 인식, HMM과 비터비 직접 구현, CRF 개요, BIO 태깅
- `05-topic-similarity` 토픽 모델과 유사도 검색 — LSA/LDA 개요, 문서 군집, 고전 검색(BM25)과의 연결

## 03-distributed-representations — 분산 표현
- `01-word2vec` word2vec 직접 구현 — 분포 가설, skip-gram·네거티브 샘플링, 벡터 연산
- `02-glove-fasttext` GloVe·fastText와 임베딩 평가 — 동시 출현 행렬, 서브워드 임베딩, 내재적/외재적 평가, 편향
- `03-sentence-embeddings` 단어에서 문장으로 — 평균 풀링의 한계, 문맥 임베딩의 필요, 문장 임베딩(SBERT 계열) 개요 (→ RAG 코스)

## 04-neural-foundations — 신경망 기초
- `01-neural-nets-backprop` 신경망과 역전파 — 퍼셉트론 → MLP, 손실·경사 하강, numpy로 역전파 직접 구현
- `02-pytorch-basics` PyTorch 기초 — 텐서, autograd, nn.Module, 옵티마이저, 학습 루프, 임베딩 층
- `03-rnn-lstm` RNN·LSTM·GRU — 순환 구조, 기울기 소실, 게이트, 문자 단위 언어 모델 학습
- `04-seq2seq-attention` seq2seq와 어텐션 — 인코더-디코더, 병목 문제, Bahdanau/Luong 어텐션, 정렬 시각화

## 05-transformers — 트랜스포머
- `01-self-attention` 셀프 어텐션 직접 구현 — Q/K/V, 스케일드 닷 프로덕트, 마스킹, 멀티 헤드
- `02-transformer-block` 트랜스포머 블록 — 위치 정보(사인파·학습형·RoPE), 잔차 연결, 정규화(Pre-LN, RMSNorm), FFN
- `03-mini-gpt` 미니 GPT 만들기 — 디코더 전용 구조, 학습 루프, 작은 말뭉치로 학습·생성
- `04-decoding-strategies` 디코딩 전략 — greedy, 빔 서치, temperature, top-k, top-p, 반복 페널티, 구조 제약 디코딩
- `05-bert-t5-families` 인코더와 인코더-디코더 계열 — BERT(MLM), RoBERTa·ELECTRA·ModernBERT, T5·BART, 어떤 과제에 무엇을

## 06-pretraining-finetuning — 사전학습과 파인튜닝
- `01-transfer-learning-hf` 전이 학습과 Hugging Face 생태계 — 사전학습 → 파인튜닝 패러다임, transformers·datasets·tokenizers, 모델 카드 읽기
- `02-finetuning-classification-ner` 분류·NER 파인튜닝 — 헤드 붙이기, 학습 설정, 과적합 대응, (샌드박스: 작은 모델을 처음부터 학습해 같은 절차 체험)
- `03-peft-lora` PEFT와 LoRA 직접 구현 — 저랭크 분해, 어댑터, QLoRA, 무엇을 얼릴 것인가
- `04-efficiency` 효율화 — 양자화, 지식 증류, 가지치기, 작은 모델의 가치
- `05-data-labeling` 데이터와 라벨링 — 데이터셋 설계, 라벨 품질, 증강, LLM을 이용한 합성 데이터와 약지도

## 07-tasks-evaluation — 과제와 평가
- `01-tasks-metrics` 주요 과제와 지표 — 분류·NER·QA·요약·번역, F1·EM·BLEU·ROUGE·BERTScore, 지표의 한계
- `02-information-extraction` 정보 추출과 구조화 — 관계 추출, 규칙+모델 혼합, LLM 구조화 출력과 검증
- `03-korean-nlp` 한국어 NLP 실전 — 형태소 분석기 비교, 띄어쓰기·맞춤법, KLUE 등 벤치마크, 한국어 모델 고르기
- `04-evaluation-error-analysis` 평가 설계와 오류 분석 — 데이터 분할·누수, 통계적 유의성, 오류 유형화, 사람 평가

## 08-llm-era — LLM 시대
- `01-scaling-to-llms` LLM으로의 스케일업 — 사전학습 데이터·목표, 지시 튜닝, RLHF·DPO 계열 정렬, 스케일링 법칙
- `02-prompting-icl` 프롬프팅과 인컨텍스트 학습 — few-shot, CoT, 왜 동작하는가에 대한 가설들, 프롬프트 민감도
- `03-embeddings-retrieval-rag` 임베딩·검색·RAG — 현대 임베딩 모델, 검색 증강의 위치 (→ RAG 코스)
- `04-agents-reasoning` 추론 모델과 에이전트 — 추론(thinking) 모델, 도구 사용, 에이전트 벤치마크
- `05-efficient-inference` 효율적 추론 — KV 캐시, 배칭, 양자화(GGUF 등), 추론 서버(vLLM 계열), speculative decoding, 긴 컨텍스트의 비용
- `06-interpretability-safety-trends` 해석 가능성·안전·최신 연구 — 기계적 해석(회로·SAE), 환각, 평가의 위기, 멀티모달, 2026 연구 동향

## 09-projects — 프로젝트
- `01-project-mini-gpt-korean` 프로젝트 1: 한국어 미니 GPT — BPE 토크나이저 → 학습 → 샘플링 → 평가
- `02-project-sentiment-pipeline` 프로젝트 2: 리뷰 감성 분석 — TF-IDF+로지스틱 → 신경망 → LLM 프롬프트 비교, 오류 분석 리포트
