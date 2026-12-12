"""실습: 리뷰 정제 파이프라인 만들기

쇼핑몰 리뷰를 분석하기 전에 거치는 정제 단계를 직접 만듭니다.

1. clean(text) — 아래 순서를 지켜 문자열 하나를 정제합니다.
   ① nfkc_keep_jamo(text) 로 유니코드 정규화 (이미 구현되어 있습니다)
   ② HTML 태그(<...>)를 공백 한 칸으로 바꿉니다
   ③ http:// 또는 https:// 로 시작하는 URL → "<URL>"
   ④ 이메일 주소 → "<EMAIL>"
   ⑤ 휴대폰 번호(010-1234-5678, 01012345678, 011-123-4567 형태) → "<PHONE>"
   ⑥ 유니코드 범주가 "Cf" 인 서식 문자(제로 폭 공백 등)를 지웁니다
   ⑦ 숫자가 아닌 같은 문자가 3번 이상 반복되면 2번으로 줄입니다 (ㅋㅋㅋㅋ → ㅋㅋ, 10000 은 그대로)
   ⑧ 연속된 공백류(스페이스, 탭, 줄바꿈, NBSP …)를 스페이스 한 칸으로 줄이고 양끝 공백을 없앱니다
2. split_sentences(text)
   - 문장 부호(. ! ?) 뒤에 공백이 올 때만 자릅니다. 문장 부호는 앞 문장에 남깁니다.
   - 잘린 앞 조각이 ABBREV 의 약어로 끝나면 다음 조각과 공백 한 칸으로 다시 붙입니다.
   - 빈 문자열은 결과에 넣지 않습니다.
3. dedupe(reviews)
   - 각 리뷰를 clean() 한 결과가 같으면 중복으로 봅니다(대소문자는 casefold() 로 무시).
   - 처음 나온 것만 남기고, 순서를 유지하며, clean() 된 문자열의 리스트를 반환합니다.
   - clean() 결과가 빈 문자열인 리뷰는 버립니다.
"""

import re
import unicodedata

ABBREV = ("Dr.", "Mr.", "Ms.", "No.", "vs.")


def nfkc_keep_jamo(text: str) -> str:
    """낱자 자모(ㅋ, ㅠ 등 U+3130~U+318F)는 보존하고 나머지만 NFKC 로 정규화한다."""
    return re.sub(r"[^㄰-㆏]+", lambda m: unicodedata.normalize("NFKC", m.group()), text)


def clean(text: str) -> str:
    text = nfkc_keep_jamo(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", "<URL>", text)
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<EMAIL>", text)
    text = re.sub(r"\b01[016789]-?\d{3,4}-?\d{4}\b", "<PHONE>", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = re.sub(r"(\D)\1{2,}", r"\1\1", text)
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for part in re.split(r"(?<=[.!?])\s+", text.strip()):
        if not part:
            continue
        if out and out[-1].endswith(ABBREV):
            out[-1] += " " + part
        else:
            out.append(part)
    return out


def dedupe(reviews: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for review in reviews:
        cleaned = clean(review)
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


if __name__ == "__main__":
    raw = "<p>배송 ＮＯ.１ 최악ㅋㅋㅋㅋ   문의: help@shop.co.kr, 010-1234-5678</p>"
    print("clean  :", clean(raw))
    print("split  :", split_sentences("3.5일 걸렸어요. Dr. Kim 추천이라 샀어요! 환불 되나요?"))
    print("dedupe :", dedupe(["굿ㅋㅋㅋ", "굿ㅋㅋ", "ＧＯＯＤ", "good", "  "]))

# ------------------------------------------------------------------ 자가 채점
_NFD = unicodedata.normalize("NFD", "배송 빨라요")
assert clean("ＡＢＣ１２３") == "ABC123", "clean ①: nfkc_keep_jamo 로 전각 문자를 반각으로 바꿔야 합니다"
assert clean(_NFD) == "배송 빨라요", "clean ①: 자모로 풀린(NFD) 한글을 완성형으로 합쳐야 합니다"
assert clean("<p>좋아요</p><br/>추천") == "좋아요 추천", "clean ②: HTML 태그는 공백으로 바꿉니다(붙여 버리면 '좋아요추천'이 됩니다)"
assert clean("후기 https://shop.co.kr/r?id=1&x=2 참고") == "후기 <URL> 참고", "clean ③: URL 전체(물음표·& 포함)를 <URL> 로 바꿉니다"
assert clean("http://a.kr 와 https://b.kr") == "<URL> 와 <URL>", "clean ③: http 와 https 모두 처리합니다"
assert clean("문의 help.me+1@shop.co.kr 로") == "문의 <EMAIL> 로", "clean ④: 이메일(점·+ 포함, 여러 단계 도메인)을 <EMAIL> 로 바꿉니다"
assert clean("연락처 010-1234-5678 / 01098765432 / 011-123-4567") == "연락처 <PHONE> / <PHONE> / <PHONE>", "clean ⑤: 하이픈이 있든 없든 휴대폰 번호를 <PHONE> 으로 바꿉니다"
assert clean("주문번호 20261127001") == "주문번호 20261127001", "clean ⑤: 01X 로 시작하지 않는 긴 숫자는 전화번호가 아닙니다"
assert clean("배​송﻿") == "배송", "clean ⑥: 범주 Cf 문자(제로 폭 공백, BOM)를 지웁니다"
assert clean("최악ㅋㅋㅋㅋㅋ!!!!") == "최악ㅋㅋ!!", "clean ⑦: 3번 이상 반복은 2번으로 줄입니다(ㅋ 은 낱자 자모 그대로여야 합니다)"
assert clean("10000원 ㅠㅠ") == "10000원 ㅠㅠ", "clean ⑦: 숫자 반복은 줄이지 않고, 2번 반복도 그대로 둡니다"
assert clean("  환불 요청\t\n합니다　 ") == "환불 요청 합니다", "clean ⑧: 모든 공백류를 스페이스 한 칸으로 줄이고 양끝을 자릅니다"
assert (
    clean("<b>ＶＩＰ</b> 고객님…  http://x.kr/a 확인!!!!! ") == "VIP 고객님.. <URL> 확인!!"
), "clean: 단계 순서를 확인하세요(정규화 → 태그 → URL → … → 반복 → 공백)"

assert split_sentences("좋아요. 또 살게요! 진짜요?") == ["좋아요.", "또 살게요!", "진짜요?"], "split_sentences: 문장 부호 뒤 공백에서 자르고 부호는 남깁니다"
assert split_sentences("배송에 3.5일 걸렸어요. 무게는 1.2kg입니다.") == [
    "배송에 3.5일 걸렸어요.",
    "무게는 1.2kg입니다.",
], "split_sentences: 소수점(뒤에 공백이 없는 마침표)에서는 자르지 않습니다"
assert split_sentences("Dr. Kim 추천 제품입니다. No. 3 상품도 좋아요.") == [
    "Dr. Kim 추천 제품입니다.",
    "No. 3 상품도 좋아요.",
], "split_sentences: 약어(Dr., No.) 뒤에서는 자르지 않습니다"
assert split_sentences("  한 문장뿐  ") == ["한 문장뿐"], "split_sentences: 양끝 공백을 없애고, 빈 조각은 넣지 않습니다"
assert split_sentences("") == [], "split_sentences: 빈 입력은 빈 리스트"

assert dedupe(["굿ㅋㅋㅋ", "굿ㅋㅋ", "ＧＯＯＤ", "good", " ​ ", "Good", "별로"]) == [
    "굿ㅋㅋ",
    "GOOD",
    "별로",
], "dedupe: clean() 결과(casefold 비교)가 같으면 처음 것만 남기고, 빈 결과는 버립니다"
assert dedupe([_NFD, "배송 빨라요", "<p>배송   빨라요</p>"]) == ["배송 빨라요"], "dedupe: NFD/NFC, 태그·공백 차이는 같은 리뷰입니다"
assert dedupe([]) == [], "dedupe: 빈 입력은 빈 리스트"
print("✅ 모든 테스트 통과!")
