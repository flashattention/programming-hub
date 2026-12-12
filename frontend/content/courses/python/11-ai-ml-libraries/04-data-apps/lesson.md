---
title: "데이터 앱: 노트북에서 대시보드까지"
summary: "분석 결과를 재현 가능한 파이프라인으로 만들고, 필터 상태와 캐시를 갖춘 앱 코어를 설계합니다. Jupyter·marimo의 실행 모델, Streamlit·Gradio의 재실행 구조, 배포와 데이터 계약까지 다룹니다."
duration: 60
level: 중급
tags: [python, pandas, streamlit, gradio, jupyter, marimo, data-app, reproducibility]
requiresKey: false
objectives:
  - 노트북의 숨은 상태가 재현성에 미치는 영향을 설명할 수 있다
  - 분석 변환을 순수 함수로 분리해 테스트 가능한 앱 코어를 만들 수 있다
  - 필터 상태와 캐시 무효화를 설계할 수 있다
  - Streamlit·Gradio의 재실행 모델과 배포 시 고려 사항을 설명할 수 있다
  - 데이터 계약과 버전 고정으로 리포트를 재현할 수 있다
---

## 왜 필요한가요?

분석은 노트북에서 시작합니다. 데이터를 읽고, 그래프를 그리고, 숫자를 확인합니다. 그런데 그 결과를 팀에 공유하려는 순간 문제가 드러납니다. 노트북 셀을 위에서부터 다시 실행하면 숫자가 달라지고, 어떤 셀이 어떤 상태를 만들었는지 알 수 없습니다. 대시보드로 옮기면 필터를 바꿀 때마다 전체 스크립트가 다시 실행되어 느려집니다.

데이터 앱은 분석 결과를 **다른 사람이 반복해서 사용할 수 있는 형태**로 만드는 일입니다. 여기에는 세 가지가 필요합니다.

- **재현 가능한 변환**: 같은 입력이면 같은 출력이 나오는 순수 함수
- **명시적 상태**: 필터·정렬·페이지가 어디에 저장되는지
- **캐시와 배포**: 반복 계산을 줄이고, 안전하게 운영

이 강의는 특정 UI 도구의 버튼 사용법보다 **앱의 코어를 어떻게 분리하는가**에 집중합니다. Jupyter·marimo·Streamlit·Gradio는 개념과 코드 예시로 다루고, 실행 예제는 pandas와 표준 라이브러리로 앱 코어를 구현합니다. 이 샌드박스에는 해당 UI 패키지가 설치되어 있지 않기 때문입니다.

## 핵심 개념 1: 노트북의 숨은 상태

Jupyter는 셀을 개별 실행합니다. 변수는 커널 메모리에 남고, 실행 순서가 파일 순서와 다를 수 있습니다.

```python
# 셀 1
df = load_orders("orders_2026_11.csv")

# 셀 2
df = df[df["status"] == "paid"]

# 셀 3
df = df[df["amount_cents"] > 0]   # 나중에 추가됨
```

셀 3을 추가한 뒤 셀 1부터 다시 실행하지 않고 셀 3만 실행하면, 이전 `df`에 필터가 중복 적용될 수 있습니다. 커널을 재시작하면 결과가 달라집니다. 이것이 **숨은 상태(hidden state)**입니다.

재현성을 높이는 습관은 다음과 같습니다.

- 공유 전에 **Restart & Run All**로 처음부터 실행합니다.
- 데이터 로딩·전처리·집계를 함수로 만들고, 노트북은 호출만 합니다.
- 셀 실행 순서에 의존하는 변수 재할당을 피합니다.
- 데이터 파일 경로·날짜·필터를 노트북 상단에 모읍니다.
- 라이브러리 버전과 데이터 버전을 기록합니다.

> [!TIP]
> 노트북을 리포트로 공유할 때는 출력만 저장한 HTML/PDF와 실행 가능한 원본을 함께 남깁니다. 출력만 있으면 재현할 수 없고, 원본만 있으면 실행 환경이 필요합니다.

## 핵심 개념 2: Jupyter와 marimo

Jupyter는 가장 널리 쓰이는 노트북 환경입니다. 셀 단위 실행, 풍부한 출력, 확장 생태계가 장점입니다. 반면 숨은 상태와 수동 재실행에 취약합니다.

marimo는 파이썬 노트북을 **반응형**으로 실행합니다. 셀 간 의존성을 추적해 한 셀이 바뀌면 영향을 받는 셀만 다시 실행합니다. 노트북 자체가 순수 파이썬 파일로 저장되어 Git diff와 리뷰가 쉽습니다.

| 항목 | Jupyter | marimo |
|---|---|---|
| 실행 모델 | 셀 수동 실행 | 의존성 기반 반응형 |
| 숨은 상태 | 생기기 쉬움 | 줄어듦 |
| 파일 형식 | `.ipynb` JSON | `.py` |
| Git 리뷰 | 출력·메타데이터 노이즈 | 일반 코드 리뷰 |
| 생태계 | 매우 넓음 | 상대적으로 작음 |

도구 선택은 팀의 습관과 배포 방식에 달립니다. 중요한 것은 어느 쪽이든 **변환 로직을 모듈로 빼고 테스트**하는 것입니다.

```python
# analysis.py — 노트북과 앱이 함께 import하는 순수 함수
def filter_orders(df, region: str | None = None, status: str | None = None):
    out = df
    if region:
        out = out[out["region"] == region]
    if status:
        out = out[out["status"] == status]
    return out.copy()

def kpis(df) -> dict:
    revenue = int(df["amount_cents"].sum())
    orders = int(len(df))
    return {
        "orders": orders,
        "revenue_cents": revenue,
        "avg_order_cents": revenue // orders if orders else 0,
        "customers": int(df["customer_id"].nunique()),
    }
```

노트북은 `filter_orders`와 `kpis`를 호출해 보여 주는 얇은 층이 됩니다.

## 핵심 개념 3: 앱 코어와 상태

데이터 앱은 입력(필터)과 출력(지표·표·차트) 사이의 변환입니다.

```mermaid
flowchart LR
    D["데이터 소스<br/>CSV·DB·API"] --> T["변환<br/>순수 함수"]
    F["필터 상태"] --> T
    T --> C["캐시<br/>집계 결과"]
    C --> V["뷰<br/>표·차트·KPI"]
    V --> U["사용자"]
    U -->|"필터 변경"| F
```

- 변환은 순수 함수로 만들어 입력이 같으면 출력이 같게 합니다.
- 상태는 필터·정렬·페이지·선택 항목을 명시적으로 담습니다.
- 캐시는 비싼 집계 결과를 재사용합니다.
- 뷰는 데이터를 받아 그리기만 합니다.

### 상태를 줄이는 법

상태가 많을수록 버그가 늘어납니다. 파생 가능한 값은 저장하지 않습니다.

- 필터에서 계산되는 `filtered_df`를 상태로 저장하지 않고 필요할 때 계산합니다.
- 선택된 행은 ID만 저장하고, 상세 데이터는 조회합니다.
- 정렬·페이지는 URL 쿼리에 두면 공유·새로고침에 강합니다.
- 상태 변경은 한 함수(`reduce`)를 거치게 해 예측 가능하게 합니다.

```python
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Filters:
    region: str = "전체"
    status: str = "전체"
    page: int = 1

def apply_action(filters: Filters, action: dict) -> Filters:
    if action["type"] == "set_region":
        return replace(filters, region=action["value"], page=1)
    if action["type"] == "set_page":
        return replace(filters, page=max(1, action["value"]))
    return filters
```

### 캐시

캐시 키는 변환에 영향을 주는 입력 전체여야 합니다. 필터·데이터 버전·집계 정의가 키에 들어가지 않으면 잘못된 결과를 재사용합니다.

```python
cache: dict[tuple, dict] = {}

def get_kpis(df, filters: Filters, data_version: str) -> dict:
    key = (filters.region, filters.status, data_version)
    if key not in cache:
        cache[key] = kpis(filter_orders(
            df,
            None if filters.region == "전체" else filters.region,
            None if filters.status == "전체" else filters.status,
        ))
    return cache[key]
```

- 데이터가 갱신되면 `data_version`을 바꿔 캐시를 무효화합니다.
- 사용자별 권한이 결과에 영향을 주면 사용자 ID도 키에 넣습니다.
- 캐시가 무한히 커지지 않도록 TTL·최대 크기를 둡니다.
- Streamlit의 `st.cache_data`는 함수 인자를 키로 사용합니다. DataFrame을 인자로 넘기면 해시 비용이 들 수 있습니다.

## 핵심 개념 4: Streamlit과 Gradio

### Streamlit

Streamlit은 스크립트를 위에서 아래로 다시 실행하는 모델입니다.

```python
import streamlit as st

st.title("주문 대시보드")
region = st.selectbox("지역", ["전체", "서울", "부산", "대구"])
status = st.radio("상태", ["전체", "paid", "pending"])

@st.cache_data(ttl=300)
def load_data():
    return read_orders()

df = load_data()
view = filter_orders(df, None if region == "전체" else region, None if status == "전체" else status)
st.metric("주문", len(view))
st.metric("매출", f"{view['amount_cents'].sum():,}원")
st.dataframe(view)
```

- 위젯이 바뀌면 스크립트 전체가 다시 실행됩니다.
- `st.session_state`에 사용자별 상태를 저장합니다.
- `st.cache_data`는 직렬화 가능한 데이터·집계에, `st.cache_resource`는 DB 연결·모델에 씁니다.
- 캐시 함수는 인자가 같으면 재계산하지 않습니다. 인자에 DataFrame 전체를 넣으면 해시 비용이 커질 수 있습니다.
- 긴 작업은 진행 표시와 타임아웃을 두고, 사용자 입력을 그대로 SQL에 넣지 않습니다.

### Gradio

Gradio는 함수 입력·출력을 빠르게 UI로 감쌉니다. 데모·내부 도구·모델 체험에 적합합니다.

```python
import gradio as gr

def summarize(region: str, status: str):
    view = filter_orders(df, None if region == "전체" else region, None if status == "전체" else status)
    return kpis(view), view.head(20)

demo = gr.Interface(
    fn=summarize,
    inputs=[gr.Dropdown(["전체", "서울", "부산"]), gr.Dropdown(["전체", "paid", "pending"])],
    outputs=[gr.JSON(), gr.Dataframe()],
)
demo.launch()
```

- 함수 시그니처와 입출력 컴포넌트를 맞춥니다.
- 인증·동시성·파일 업로드 제한을 확인합니다.
- 공개 데모에 민감 데이터를 넣지 않습니다.
- `share=True` 같은 외부 공유 옵션은 정책과 비용을 확인합니다.

두 도구 모두 **뷰 계층**입니다. 변환과 캐시를 그 안에만 두면 테스트하기 어렵고 다른 UI로 옮기기 힘듭니다.

## 핵심 개념 5: 성능과 데이터 크기

대시보드가 느린 이유는 대개 전체 데이터를 매번 읽고 집계하기 때문입니다.

- 원본에서 필요한 컬럼만 읽습니다.
- 필터·집계를 DB에서 수행합니다.
- 자주 쓰는 집계는 사전 계산합니다.
- 페이지네이션으로 한 번에 보여 줄 행을 제한합니다.
- 큰 파일은 Parquet 같은 컬럼형 형식을 씁니다.
- 캐시 키에 데이터 버전을 넣고, 갱신 주기를 정합니다.

```python
# 나쁜 예: 매 요청 전체 CSV 파싱
df = pd.read_csv("orders.csv")

# 나쁜 예: 사용자 입력을 그대로 SQL에 보간
query = f"SELECT * FROM orders WHERE region = '{region}'"

# 좋은 예: 파라미터 바인딩
cursor.execute("SELECT * FROM orders WHERE region = ?", (region,))
```

앱의 응답 시간은 첫 화면, 필터 변경, 상세 조회로 나눠 측정합니다. 평균보다 **p95 지연**을 봅니다.

## 핵심 개념 6: 재현성과 데이터 계약

리포트 숫자가 바뀌는 이유는 코드만이 아닙니다. 데이터 스키마·단위·기준일이 바뀌면 결과가 달라집니다.

- 데이터 소스의 스키마와 단위를 문서화합니다. 금액은 원 단위 정수인지, 센트인지 명시합니다.
- 기준 시간대와 집계 기간을 명시합니다.
- 원본 데이터 버전(파일 해시·스냅샷 날짜)을 기록합니다.
- 변환 함수에 입력 검증을 둡니다. 필수 컬럼·타입·허용 범주를 확인합니다.
- 결과에 데이터 기준일과 생성 시각을 표시합니다.
- 라이브러리 버전을 고정합니다. `uv.lock`·`requirements.txt`를 함께 보관합니다.
- 리포트 생성 코드를 정기 실행하고, 이전 결과와 비교해 급격한 변화를 알립니다.

Pydantic이나 pandera로 데이터 계약을 표현할 수 있습니다. 작은 앱이라도 필수 컬럼과 타입 검사만으로 많은 사고를 막습니다.

## 핵심 개념 7: 테스트와 배포

### 테스트

- 변환 함수는 작은 DataFrame 픽스처로 단위 테스트합니다.
- KPI는 알려진 입력에 대해 정확한 값을 검증합니다.
- 필터 조합·빈 결과·결측치·이상치를 케이스로 둡니다.
- 캐시는 같은 키에서 재계산하지 않고, 키가 바뀌면 재계산하는지 확인합니다.
- UI는 핵심 흐름만 스모크 테스트합니다. 모든 위젯을 자동화하는 비용은 큽니다.

```python
def test_kpis_empty():
    empty = orders_df.iloc[0:0]
    result = kpis(empty)
    assert result["orders"] == 0
    assert result["avg_order_cents"] == 0
```

### 배포

- 컨테이너 이미지에 코드·의존성·설정을 고정합니다.
- 비밀 값은 환경 변수·시크릿 저장소로 주입합니다.
- 인증·권한·감사 로그를 둡니다.
- 데이터베이스 연결 풀과 앱 동시성을 맞춥니다.
- 헬스 체크와 재시작 정책을 설정합니다.
- 대시보드가 죽으면 업무가 멈추는지, 대체 경로가 있는지 정합니다.

▶ 오른쪽 IDE의 examples/02_app_state.py 를 실행해 보세요.

## 실무에서는

**노트북은 탐색, 앱은 반복 사용**에 맞습니다. 탐색 결과를 그대로 프로덕션 앱으로 옮기지 말고, 검증된 변환만 모듈로 승격합니다.

**숫자의 출처를 보여 줍니다.** 데이터 기준일, 필터, 집계 정의를 화면에 표시합니다. 사용자가 "왜 이 숫자지?"를 물을 때 답할 수 있어야 합니다.

**캐시를 관측합니다.** hit/miss, 재계산 시간, 캐시 크기를 봅니다. 캐시가 잘못된 값을 오래 제공하면 없는 것만 못합니다.

**권한을 데이터 계층에서 겁니다.** UI에서 버튼을 숨기는 것으로는 부족합니다. 쿼리·API에서 사용자 권한을 확인합니다.

**변경을 공지합니다.** 지표 정의가 바뀌면 대시보드에 변경 이력과 기준일을 남깁니다.

### 노트북에서 앱으로 승격하는 순서

1. 노트북에서 분석 질문과 필요한 지표를 확정합니다.
2. 반복되는 변환을 `analysis.py` 같은 모듈의 순수 함수로 옮깁니다.
3. 작은 픽스처로 함수 테스트를 작성합니다.
4. 필터·정렬·페이지 상태를 데이터클래스나 URL 파라미터로 정의합니다.
5. 캐시 키와 무효화 규칙을 정합니다.
6. Streamlit·Gradio·API 중 하나를 얇은 뷰로 붙입니다.
7. 데이터 기준일·버전·권한을 화면과 쿼리에 반영합니다.
8. 배포 후 첫 화면·필터 변경·상세 조회 지연을 측정합니다.

이 순서를 지키면 UI를 바꿔도 분석 로직과 테스트는 그대로 남습니다. 반대로 노트북 셀을 복사해 앱에 붙이면 같은 계산이 여러 곳에 생기고, 숫자가 서로 달라지는 순간을 맞게 됩니다.

### 정기 리포트

대시보드가 필요 없는 이해관계자에게는 정기 리포트가 더 적합합니다. 같은 변환 함수로 Markdown·HTML·CSV를 생성하고, 데이터 기준일과 버전을 제목에 넣습니다. 생성 실패와 숫자 급변을 알림으로 받고, 이전 리포트와 비교해 차이를 설명할 수 있어야 합니다. 리포트를 만드는 코드도 테스트 대상이며, 수동 복사·붙여넣기보다 재현 가능한 스크립트가 낫습니다.

**흔한 실수**를 정리합니다.

- 노트북 셀을 순서 없이 실행해 결과를 공유합니다.
- 변환을 UI 코드 안에만 둡니다.
- 캐시 키에 데이터 버전·권한을 넣지 않습니다.
- 전체 데이터를 매 요청 읽습니다.
- 사용자 입력을 SQL에 보간합니다.
- 공개 데모에 개인정보를 넣습니다.
- 라이브러리 버전을 고정하지 않습니다.
- 지표 정의와 기준일을 표시하지 않습니다.

## 정리

- 노트북의 숨은 상태를 줄이고, 공유 전에 처음부터 다시 실행합니다.
- 변환을 순수 함수로 분리해 노트북·앱·테스트가 같은 코드를 쓰게 합니다.
- 상태는 최소화하고, 필터·페이지·데이터 버전을 명시합니다.
- 캐시 키에 영향을 주는 모든 입력을 넣고, 무효화·크기 제한을 둡니다.
- Streamlit·Gradio는 뷰 계층으로 사용하고, 재실행·캐시·배포 비용을 이해합니다.
- 데이터 계약·버전 고정·기준일 표시로 리포트를 재현합니다.

## 다음 강의 예고

다음 모듈 [현업과 최신 트렌드](/courses/python/12-professional-trends/01-design-patterns)에서는 파이썬다운 설계 패턴과 클린 아키텍처, 안티패턴, 코드 리뷰 체크리스트를 다룹니다. 이후 캡스톤에서 수집·파이프라인·API·앱을 하나로 묶습니다.

## 더 읽을거리

- [Streamlit 문서](https://docs.streamlit.io/)
- [Gradio 문서](https://www.gradio.app/docs)
- [marimo 문서](https://docs.marimo.io/)
- [Jupyter — Reproducibility](https://jupyter.org/)
- [pandas — 데이터 변환](https://pandas.pydata.org/docs/user_guide/index.html)
