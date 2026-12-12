---
title: "스크래핑: BeautifulSoup과 예의 바른 수집"
summary: "BeautifulSoup으로 상품 카드와 표를 파싱하고, 가격·재고 같은 값을 정규화하며, 페이지네이션과 중복 제거를 설계합니다. Playwright가 필요한 순간과 robots.txt·속도 제한·캐시 같은 예의 바른 수집 원칙을 다룹니다."
duration: 60
level: 중급
tags: [python, beautifulsoup, scraping, html, automation, playwright]
requiresKey: false
objectives:
  - BeautifulSoup 선택자로 카드·표·링크를 구조적으로 추출할 수 있다
  - 가격·재고·누락 값을 정규화하고 스키마를 검증할 수 있다
  - 페이지네이션과 중복 제거를 갖춘 수집 흐름을 만들 수 있다
  - robots.txt와 속도 제한을 지키는 수집기를 설계할 수 있다
  - 정적 HTML과 동적 페이지의 차이, Playwright의 비용을 설명할 수 있다
---

## 왜 필요한가요?

모든 데이터가 API로 제공되지는 않습니다. 공급사 가격표, 공공기관 게시판, 경쟁사 상품 목록, 사내 레거시 시스템의 HTML 표는 여전히 웹 페이지로만 존재합니다. 이 데이터를 사람이 복사·붙여넣기로 옮기면 느리고, 실수하고, 출처를 잃습니다.

스크래핑은 웹 페이지를 가져와 구조를 해석하고 데이터로 바꾸는 작업입니다. 하지만 "긁어 오면 된다"는 접근은 오래가지 않습니다. 페이지 구조가 조금만 바뀌어도 파서가 깨지고, 요청을 너무 빠르게 보내면 차단되며, 이용 약관을 위반할 수 있습니다. 동적 페이지는 단순 HTML 요청으로는 내용이 비어 있습니다.

이 강의는 **파싱을 테스트 가능한 코드로 분리**하고, **수집 예절과 유지보수**를 함께 설계하는 데 초점을 둡니다. 예제는 로컬 HTML 문자열만 사용하므로 네트워크 없이 실행됩니다.

> [!WARNING]
> 스크래핑 전에 대상 사이트의 이용 약관, robots.txt, 저작권, 개인정보 정책을 확인해야 합니다. 로그인 뒤 데이터, 개인정보, 결제 정보는 별도의 법적 검토가 필요합니다. 기술적으로 가능하다는 것이 허용된다는 뜻은 아닙니다.

## 핵심 개념 1: 수집 파이프라인

스크래핑은 한 함수가 아니라 단계의 연속입니다.

```mermaid
flowchart LR
    F["가져오기<br/>HTTP·브라우저"] --> P["파싱<br/>HTML → 구조"]
    P --> N["정규화<br/>가격·날짜·텍스트"]
    N --> V["검증<br/>필수 필드·타입"]
    V --> D["중복 제거<br/>ID·해시"]
    D --> S["저장<br/>DB·파일"]
```

- **가져오기**: `httpx`로 HTML을 받거나, 동적 페이지면 브라우저를 씁니다.
- **파싱**: BeautifulSoup으로 DOM을 탐색합니다.
- **정규화**: `"39,000원"`을 `39000`으로, 날짜 문자열을 `date`로 바꿉니다.
- **검증**: 필수 필드, 타입, 범위를 확인합니다.
- **중복 제거**: 상품 ID·URL·해시로 같은 항목을 한 번만 저장합니다.
- **저장**: 원본 HTML과 파싱 결과를 함께 남기면 재처리와 디버깅이 쉽습니다.

각 단계를 분리하면 파서를 HTML 문자열로 테스트할 수 있고, 사이트가 바뀌었을 때 어느 단계가 깨졌는지 빨리 알 수 있습니다.

## 핵심 개념 2: BeautifulSoup 기본

```python
from bs4 import BeautifulSoup

html = """
<section class="products">
  <article class="product" data-id="P-100">
    <h3 class="name">무선 키보드</h3>
    <span class="price">39,000원</span>
  </article>
  <article class="product" data-id="P-200">
    <h3 class="name">USB-C 허브</h3>
    <span class="price">25,500원</span>
    <span class="badge">품절</span>
  </article>
</section>
"""

soup = BeautifulSoup(html, "html.parser")
for card in soup.select("article.product"):
    name = card.select_one("h3.name").get_text(strip=True)
    price = card.select_one("span.price").get_text(strip=True)
    print(card["data-id"], name, price)
```

- `select`는 CSS 선택자로 여러 요소를, `select_one`은 첫 요소를 찾습니다.
- `get_text(strip=True)`는 자식 텍스트를 합치고 앞뒤 공백을 제거합니다.
- 속성은 `card["data-id"]`로 읽습니다. 없으면 `KeyError`가 나므로 `card.get("data-id")`를 씁니다.
- `html.parser`는 표준 라이브러리 기반이고, `lxml`은 빠르지만 별도 의존성입니다. 이 환경에는 둘 다 있습니다.

### 선택자 전략

- `div > span.price`처럼 구조에 의존하는 선택자는 레이아웃 변경에 약합니다.
- `data-testid`, `data-id`, `itemprop` 같은 의미 있는 속성이 있으면 우선합니다.
- 클래스 이름은 빌드 도구가 해시를 붙일 수 있습니다. `class*="price"` 같은 부분 일치는 유연하지만 오탐이 늘어납니다.
- 텍스트로 찾는 방식(`string="가격"`)은 다국어·문구 변경에 취약합니다.
- 선택자는 한 곳에 모아 상수로 관리합니다. 사이트 변경 시 수정 지점이 줄어듭니다.

## 핵심 개념 3: 카드에서 레코드로

실제 카드에는 값이 빠지거나 형식이 제각각입니다. 파서는 **없을 수 있음**을 전제로 써야 합니다.

```python
import re

PRICE = re.compile(r"([\d,]+)\s*원")

def parse_price(text: str | None) -> int | None:
    if not text:
        return None
    match = PRICE.search(text)
    if match is None:
        return None
    return int(match.group(1).replace(",", ""))

def parse_card(card) -> dict:
    name_el = card.select_one(".name")
    price_el = card.select_one(".price")
    return {
        "id": card.get("data-id"),
        "name": name_el.get_text(strip=True) if name_el else None,
        "price_cents": parse_price(price_el.get_text(" ", strip=True) if price_el else None),
        "in_stock": card.select_one(".badge") is None,
    }
```

- `price_cents`는 원 단위 정수로 저장합니다. 부동소수점으로 금액을 다루지 않습니다.
- 품절 배지의 존재로 재고를 추론할 수 있지만, 사이트마다 표현이 다릅니다. 가능하면 `itemprop="availability"`나 JSON-LD를 우선합니다.
- `None`을 허용할지, 필수 필드로 만들지 정해야 합니다. 필수인데 없으면 그 레코드를 버리고 로그를 남깁니다.
- 이름에 특수문자·중복 공백이 있으면 `" ".join(text.split())`으로 정리합니다.

### 표 파싱

```python
def parse_table(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.orders tbody tr"):
        cells = [td.get_text(strip=True) for td in tr.select("td")]
        if len(cells) < 4:
            continue
        rows.append({
            "order_id": cells[0],
            "customer": cells[1],
            "amount_cents": parse_price(cells[2]),
            "status": cells[3],
        })
    return rows
```

표는 헤더 순서가 바뀔 수 있습니다. 가능하면 `thead th`의 텍스트로 컬럼 인덱스를 매핑하고, 셀 수가 맞지 않는 행은 건너뜁니다. `rowspan`·`colspan`이 있으면 단순 인덱스 파싱이 깨지므로 별도 처리가 필요합니다.

### JSON-LD와 메타 태그

많은 상품 페이지가 구조화 데이터를 함께 제공합니다.

```python
import json

def parse_json_ld(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "{}")
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        out.extend(i for i in items if isinstance(i, dict))
    return out
```

JSON-LD가 있으면 가격·재고·이름을 더 안정적으로 읽을 수 있습니다. 다만 모든 사이트에 있는 것은 아니고, 값이 마케팅용으로 부정확할 수도 있습니다.

## 핵심 개념 4: 페이지네이션과 중복 제거

목록은 여러 페이지에 나뉘고, 페이지 경계에서 같은 항목이 반복될 수 있습니다.

```python
def collect_pages(fetch_page, first_url: str, max_pages: int = 50) -> list[dict]:
    seen: dict[str, dict] = {}
    url: str | None = first_url
    pages = 0
    while url and pages < max_pages:
        html = fetch_page(url)
        soup = BeautifulSoup(html, "html.parser")
        for card in soup.select("article.product"):
            item = parse_card(card)
            if item["id"] and item["id"] not in seen:
                seen[item["id"]] = item
        next_link = soup.select_one('a[rel="next"]')
        url = next_link["href"] if next_link else None
        pages += 1
    return list(seen.values())
```

- `max_pages`로 무한 루프를 막습니다.
- ID가 없으면 정규화한 URL이나 내용 해시를 키로 씁니다.
- 같은 ID의 값이 페이지마다 다르면 어떤 것을 신뢰할지 규칙을 정합니다. 보통 마지막 값 또는 상세 페이지 값을 씁니다.
- 상대 URL은 `urljoin(base, href)`로 절대 URL로 바꿉니다.
- `rel="next"`가 없으면 페이지 번호·커서를 관찰해 규칙을 만듭니다. 사이트마다 다릅니다.

## 핵심 개념 5: 동적 페이지와 Playwright

`httpx.get()`으로 받은 HTML에 상품이 없고 "로딩 중"만 있다면, JavaScript가 데이터를 그리는 페이지입니다. 이때는 브라우저 자동화가 필요합니다.

Playwright는 실제 브라우저를 띄워 페이지를 렌더링하고, 클릭·입력·스크롤·대기를 제어합니다.

```python
# Playwright 개념 예시 (이 환경에는 설치되어 있지 않습니다)
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://shop.example/products", wait_until="networkidle")
    page.wait_for_selector("article.product")
    html = page.content()
    browser.close()
```

- `wait_for_selector`로 요소가 나타날 때까지 기다립니다. 고정 `sleep`은 느리거나 불안정합니다.
- 브라우저는 메모리와 CPU를 많이 쓰고, 컨테이너 이미지도 커집니다.
- 로그인·쿠키·세션을 다루려면 인증 상태를 저장·재사용합니다.
- 안티봇·캡차·요금제는 기술적 우회가 아니라 정책 문제입니다. 허용 범위를 먼저 확인합니다.
- 브라우저 자동화는 테스트에도 쓰입니다. E2E 테스트와 스크래핑은 목적이 다르지만 도구는 겹칩니다.

**먼저 확인할 것**: 페이지가 호출하는 내부 API가 있는지 개발자 도구의 네트워크 탭에서 봅니다. 공개 API나 JSON 엔드포인트가 있으면 HTML 파싱보다 안정적입니다. 다만 그 API도 이용 약관과 인증 정책을 따릅니다.

## 핵심 개념 6: 예의 바른 수집

### robots.txt

`urllib.robotparser`로 규칙을 읽을 수 있습니다. 실제 크롤러는 사이트의 `/robots.txt`를 가져와 확인합니다.

```python
from urllib.robotparser import RobotFileParser

rp = RobotFileParser()
rp.parse([
    "User-agent: *",
    "Disallow: /admin/",
    "Crawl-delay: 1",
])
print(rp.can_fetch("hub-bot/1.0", "https://shop.example/products"))
print(rp.can_fetch("hub-bot/1.0", "https://shop.example/admin/orders"))
```

robots.txt는 법적 허가가 아니라 크롤러에 대한 지침입니다. 이용 약관과 별개로 확인해야 합니다.

### 속도 제한

- 호스트별 최소 간격을 둡니다. 예: 1초에 1회.
- 동시 연결 수를 2~4개로 제한합니다.
- `Retry-After`와 429를 존중합니다.
- 야간·주말 등 상대 서비스가 한가한 시간을 고려합니다.
- 전체 수집량과 실행 시간 상한을 둡니다.

속도 제한은 `time.sleep`을 직접 넣기보다 **주입 가능한 시계와 sleep**으로 만들어 테스트합니다. 그래야 테스트가 실제로 기다리지 않습니다.

### 캐시와 증분 수집

같은 페이지를 매번 다시 받지 않습니다.

- `ETag`·`Last-Modified`를 저장하고 조건부 요청을 보냅니다.
- 원본 HTML을 날짜별로 보관해 파서 변경 시 재처리합니다.
- 마지막 수집 시각 이후 변경된 항목만 갱신합니다.
- 실패한 URL만 재시도 큐에 넣습니다.

### 신원과 연락처

User-Agent에 봇 이름과 연락처를 넣고, 과도한 요청이 있으면 연락받을 수 있게 합니다. 익명 프록시로 제한을 우회하는 것은 신뢰를 잃는 방법입니다.

## 핵심 개념 7: 파서 테스트와 스키마 드리프트

사이트 구조는 예고 없이 바뀝니다. 파서를 HTML 픽스처로 테스트하면 변경을 빨리 감지할 수 있습니다.

```python
def test_parse_card_handles_missing_price():
    html = '<article class="product" data-id="P-1"><h3 class="name">키보드</h3></article>'
    item = parse_card(BeautifulSoup(html, "html.parser").select_one("article.product"))
    assert item["id"] == "P-1"
    assert item["price_cents"] is None
```

- 정상·누락·이상한 공백·품절 등 변형을 픽스처로 둡니다.
- 파싱 결과 수, 필수 필드 채움률, 가격 범위를 모니터링합니다.
- 갑자기 결과가 0건이면 선택자 변경이나 차단을 의심합니다.
- 원본 HTML 일부를 실패 로그에 남기되 개인정보는 마스킹합니다.

▶ 오른쪽 IDE의 examples/01_parse_products.py 를 실행해 보세요.

## 실무에서는

**수집 목적과 보존 기간을 문서화합니다.** 왜 수집하는지, 어디에 저장하는지, 언제 지우는지 정합니다. 개인정보가 섞이면 최소 수집과 접근 제어가 필요합니다.

**파서와 수집기를 분리합니다.** `fetch(url) -> html`과 `parse(html) -> records`를 나누면 파서를 네트워크 없이 테스트하고, 수집 정책을 따로 바꿀 수 있습니다.

**스키마를 검증합니다.** Pydantic 모델로 필수 필드·타입·가격 범위를 확인합니다. 검증 실패는 조용히 버리지 말고 비율을 기록합니다.

**변경을 감지합니다.** 페이지 해시, 결과 건수, 필드 채움률, 가격 분포를 이전 실행과 비교합니다. 급격한 변화는 알림으로 받습니다.

**법적·윤리적 경계를 지킵니다.** 로그인 우회, 캡차 우회, 개인정보 수집, 과도한 요청은 피합니다. 공식 API나 데이터 제공 계약이 있으면 그것을 우선합니다.

**흔한 실수**를 정리합니다.

- `select_one(...).text`를 바로 호출해 `None`에서 터집니다.
- 가격을 float로 저장해 반올림 오차를 만듭니다.
- 페이지 상한·중복 제거 없이 무한히 순회합니다.
- 고정 `sleep`으로 동적 페이지를 기다립니다.
- 사이트 구조 변경을 테스트 없이 맞습니다.
- robots.txt와 약관을 확인하지 않습니다.
- 요청을 너무 빠르게 보내 차단됩니다.
- 원본 HTML을 남기지 않아 파서를 재처리할 수 없습니다.

## 정리

- 스크래핑은 가져오기·파싱·정규화·검증·중복 제거·저장의 파이프라인입니다.
- BeautifulSoup의 `select`·`select_one`으로 구조를 탐색하고, 누락 값을 전제로 파서를 씁니다.
- 가격은 정수로, 날짜는 명시적 타입으로 정규화합니다.
- 페이지네이션에는 상한과 중복 제거를 두고, 상대 URL을 절대 URL로 바꿉니다.
- 동적 페이지는 Playwright가 필요할 수 있지만 비용과 정책을 먼저 따집니다.
- robots.txt·속도 제한·캐시·신원 표시로 상대 서비스에 예의를 지킵니다.

## 다음 강의 예고

다음 강의 [테스트 가능한 서비스 설계](/courses/python/10-web-backend-libraries/06-service-design)에서는 지금까지 만든 HTTP·API·DB·수집 코드를 계층으로 나누고, 의존성 역전과 오류·설정·로깅 표준화로 유지보수 가능한 구조를 만듭니다.

## 더 읽을거리

- [BeautifulSoup 문서](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Playwright for Python](https://playwright.dev/python/)
- [RFC 9309 — Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309)
- [Google — 스크래핑과 크롤링 정책](https://developers.google.com/search/docs/crawling-indexing/overview-google-crawlers)
- [MDN — CSS 선택자](https://developer.mozilla.org/ko/docs/Web/CSS/CSS_selectors)
