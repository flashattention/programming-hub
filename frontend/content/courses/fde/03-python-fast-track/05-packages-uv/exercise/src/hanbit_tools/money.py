"""금액 문자열 처리. (이 파일은 완성되어 있습니다)"""


def parse_amount(text: str) -> int:
    """'290,000' / '84000원' 같은 금액 문자열을 정수(원)로."""
    cleaned = text.replace(",", "").replace("원", "").strip()
    if not cleaned:
        raise ValueError("금액이 비어 있음")
    return int(cleaned)
