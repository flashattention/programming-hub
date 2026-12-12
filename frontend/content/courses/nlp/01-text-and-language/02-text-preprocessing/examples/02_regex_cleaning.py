"""정규 표현식으로 고객 리뷰 정제하기.

한 단계씩 적용하며 문자열이 어떻게 바뀌는지 출력합니다.
순서가 중요합니다: 유니코드 정규화 → 구조(HTML·URL) → 개인정보 → 반복·공백.
"""

import re
import unicodedata

raw = (
    "<p>배송 ＮＯ.１２３ 진짜 최악ㅋㅋㅋㅋㅋㅋ!!!!!   10000원 날림. 문의는 help@shop.co.kr 또는 010-1234-5678 로 주세요…"
    "<br/>후기 👉 https://shop.co.kr/review?id=42&utm=x 참고​하세요ㅠㅠㅠㅠ</p>"
)

steps: list[tuple[str, str]] = [("원문", raw)]


def step(name: str, text: str) -> str:
    steps.append((name, text))
    return text




def nfkc_keep_jamo(text: str) -> str:
    """낱자 자모(ㅋ, ㅠ 등 U+3130~U+318F)는 보존하고 나머지만 NFKC. (이유는 01 예제 3-1 참고)"""
    return re.sub(r"[^\u3130-\u318f]+", lambda m: unicodedata.normalize("NFKC", m.group()), text)


t = raw
t = step("1. NFKC 정규화(낱자 자모 보존)", nfkc_keep_jamo(t))
t = step("2. HTML 태그 제거", re.sub(r"<[^>]+>", " ", t))
t = step("3. URL → <URL>", re.sub(r"https?://\S+", "<URL>", t))
t = step("4. 이메일 → <EMAIL>", re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<EMAIL>", t))
t = step("5. 전화번호 → <PHONE>", re.sub(r"\b01[016789]-?\d{3,4}-?\d{4}\b", "<PHONE>", t))
t = step("6. 서식 문자(Cf) 제거", "".join(ch for ch in t if unicodedata.category(ch) != "Cf"))
t = step("7. 3번 이상 반복 → 2번 (숫자 제외)", re.sub(r"(\D)\1{2,}", r"\1\1", t))
t = step("8. 공백 정리", re.sub(r"\s+", " ", t).strip())

for name, text in steps:
    print(f"[{name}]\n  {text!r}\n")

# ---- 자주 쓰는 한글 관련 패턴
print("=== 한글 문자 클래스 ===")
sample = "가격 12,900원!! ㅋㅋ 굿good ㅏㅏ 👍"
patterns = {
    "완성형 한글 [가-힣]+": r"[가-힣]+",
    "자음만 [ㄱ-ㅎ]+": r"[ㄱ-ㅎ]+",
    "모음만 [ㅏ-ㅣ]+": r"[ㅏ-ㅣ]+",
    "숫자(쉼표 포함)": r"\d[\d,]*",
    "한글·영문·숫자 아닌 것": r"[^가-힣ㄱ-ㅎㅏ-ㅣa-zA-Z0-9\s]+",
}
for name, pat in patterns.items():
    print(f"  {name:<22} → {re.findall(pat, sample)}")

# ---- 탐욕적(greedy) 매칭 함정
print("\n=== 흔한 실수: 탐욕적 매칭 ===")
html = "<b>무료배송</b> 상품 <b>오늘출발</b>"
print("  <.+>  →", re.findall(r"<.+>", html), " (가능한 한 길게 먹는다)")
print("  <.+?> →", re.findall(r"<.+?>", html), " (가능한 한 짧게)")
print("  <[^>]+> →", re.findall(r"<[^>]+>", html), " (의도를 문자 클래스로 직접 표현 — 가장 안전)")

# ---- 반복 축약이 숫자를 망가뜨린다
print("\n=== 흔한 실수: 숫자까지 줄이는 반복 축약 ===")
price = "10000원 환불ㅋㅋㅋㅋ"
print(f"  (.)\\1{{2,}}   → {re.sub(r'(.)\1{2,}', r'\1\1', price)!r}   ← 10000원이 100원이 됐습니다")
print(f"  (\\D)\\1{{2,}}  → {re.sub(r'(\D)\1{2,}', r'\1\1', price)!r}")

# ---- 지나친 정제는 정보를 지운다
print("\n=== 흔한 실수: 과한 정제 ===")
review = "별로... 안 좋아요 ㅠㅠ :("
over = re.sub(r"[^가-힣\s]", "", review)
print(f"  원문 {review!r} → 한글만 남기기 {over!r}")
print("  → 'ㅠㅠ', ':(' 같은 감정 신호가 사라졌습니다. 무엇을 지울지는 과제(감성 분석인지 검색인지)가 정합니다.")
