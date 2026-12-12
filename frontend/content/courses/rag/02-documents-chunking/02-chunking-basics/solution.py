"""실습: 청킹 함수 두 개 직접 만들기 — 고정 크기 + 겹침, 재귀 문자 분할

1. fixed_chunks(text, size, overlap=0)
   - text 를 size 글자씩 자릅니다. 다음 조각은 앞 조각보다 (size - overlap) 글자 뒤에서 시작합니다
     → 이웃한 두 조각은 overlap 글자만큼 겹칩니다
   - 어떤 조각이 text 의 끝까지 담았으면 거기서 멈춥니다 (앞 조각에 다 들어 있는 꼬리 조각을 만들지 않습니다)
   - overlap 이 0 보다 작거나 size 이상이면 ValueError 를 일으킵니다
   - 빈 문자열이면 빈 리스트

2. recursive_split(text, chunk_size, separators=SEPARATORS)
   큰 경계부터 시도해, 조각이 chunk_size 이하가 될 때까지만 더 잘게 내려갑니다.
   a. text 가 chunk_size 이하면 [text] (빈 문자열이면 [])
   b. separators 의 첫 구분자 sep 로 나눕니다. 이미 있는 split_keep(text, sep) 을 쓰세요
      (구분자를 앞 조각 끝에 붙여 두므로, 조각을 이어 붙이면 원문이 됩니다)
      - sep 가 "" 이면 더 내려갈 경계가 없습니다: chunk_size 글자씩 그냥 자른 조각들을 반환합니다
   c. 나눈 조각 중 chunk_size 보다 큰 것만 '나머지 구분자들'로 재귀 호출해 더 잘게 나눕니다
   d. 이렇게 얻은 작은 조각들을 앞에서부터 차례로 합칩니다:
      지금까지 모은 것에 다음 조각을 붙여도 chunk_size 이하면 붙이고, 넘으면 모은 것을 결과에 넣고 새로 시작합니다
   결과의 모든 조각은 chunk_size 이하이고, "".join(결과) == text 입니다.
"""

import re
from pathlib import Path

SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def split_keep(text: str, sep: str) -> list[str]:
    """sep 로 나누되 구분자를 앞 조각 끝에 붙여 둔다. 예: split_keep("가. 나. 다", ". ") → ["가. ", "나. ", "다"]"""
    parts = text.split(sep)
    return [p + sep for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


# 1. 고정 크기 + 겹침
def fixed_chunks(text: str, size: int, overlap: int = 0) -> list[str]:
    if not 0 <= overlap < size:
        raise ValueError("overlap 은 0 이상이고 size 보다 작아야 합니다")
    step = size - overlap
    chunks = []
    for start in range(0, len(text), step):
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            break
    return chunks


# 2. 재귀 문자 분할
def recursive_split(text: str, chunk_size: int, separators: list[str] = SEPARATORS) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text else []
    sep, rest = separators[0], separators[1:]
    if sep == "":
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]
    small: list[str] = []
    for part in split_keep(text, sep):
        if len(part) <= chunk_size:
            small.append(part)
        else:
            small.extend(recursive_split(part, chunk_size, rest))
    merged: list[str] = []
    current = ""
    for piece in small:
        if current and len(current) + len(piece) > chunk_size:
            merged.append(current)
            current = ""
        current += piece
    if current:
        merged.append(current)
    return merged


if __name__ == "__main__":
    policy = Path("data/policy.txt").read_text(encoding="utf-8")
    for i, c in enumerate(recursive_split(policy, 200)):
        one = c.strip().replace("\n", "⏎")
        print(f"[{i}] {len(c):>3}자  {one[:28]} … {one[-24:]}")

    # ------------------------------------------------------------------ 자가 채점
    # 1) 고정 크기
    abc = "abcdefghij"
    assert fixed_chunks(abc, 4) == ["abcd", "efgh", "ij"], f"겹침 없이 4글자씩: {fixed_chunks(abc, 4)}"
    assert fixed_chunks(abc, 4, 2) == ["abcd", "cdef", "efgh", "ghij"], (
        f"겹침 2: 다음 조각은 2글자 뒤에서 시작하고, 끝까지 담았으면 멈춥니다: {fixed_chunks(abc, 4, 2)}"
    )
    assert fixed_chunks(abc, 6, 5) == ["abcdef", "bcdefg", "cdefgh", "defghi", "efghij"], "겹침 5: 한 글자씩 나아갑니다"
    assert fixed_chunks(abc, 10) == [abc] and fixed_chunks(abc, 50, 10) == [abc], "size 가 글보다 크거나 같으면 조각은 하나입니다"
    assert fixed_chunks("", 5) == [], "빈 문자열이면 빈 리스트입니다"
    for bad in [(4, 4), (4, 7), (4, -1)]:
        try:
            fixed_chunks(abc, *bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"size={bad[0]}, overlap={bad[1]} 이면 ValueError 를 일으켜야 합니다 (무한 반복이나 잘못된 조각을 막습니다)")
    for size, overlap in [(200, 0), (200, 40), (150, 149), (333, 100)]:
        cs = fixed_chunks(policy, size, overlap)
        assert all(len(c) == size for c in cs[:-1]) and 0 < len(cs[-1]) <= size, "마지막을 뺀 모든 조각은 정확히 size 글자입니다"
        assert all(a[-overlap:] == b[:overlap] for a, b in zip(cs, cs[1:])) if overlap else True, "이웃한 조각은 overlap 글자만큼 겹쳐야 합니다"
        rebuilt = cs[0] + "".join(c[overlap:] for c in cs[1:])
        assert rebuilt == policy, f"겹친 부분을 빼고 이으면 원문이 되어야 합니다 (size={size}, overlap={overlap})"
        assert policy.endswith(cs[-1]) and (len(cs) == 1 or not cs[-2].endswith(cs[-1])), "꼬리 조각이 앞 조각에 통째로 들어 있으면 안 됩니다"

    # 2) 재귀 분할
    assert recursive_split("", 10) == [], "빈 문자열이면 빈 리스트입니다"
    assert recursive_split("짧은 글", 10) == ["짧은 글"], "chunk_size 이하면 그대로 한 조각입니다"

    paras = "가가가가가\n\n나나나나나\n\n다다다다다"
    assert recursive_split(paras, 8) == ["가가가가가\n\n", "나나나나나\n\n", "다다다다다"], (
        f"문단이 각각 제한 안에 들어가면 문단 경계에서만 자릅니다: {recursive_split(paras, 8)}"
    )
    assert recursive_split(paras, 14) == ["가가가가가\n\n나나나나나\n\n", "다다다다다"], (
        f"이웃한 작은 조각은 chunk_size 까지 다시 합칩니다: {recursive_split(paras, 14)}"
    )

    mixed = "첫 문단은 짧다.\n\n둘째 문단은 길다. 문장이 여럿이다. 그래서 문장 경계로 내려가야 한다.\n\n끝."
    got = recursive_split(mixed, 25)
    assert got == ["첫 문단은 짧다.\n\n", "둘째 문단은 길다. 문장이 여럿이다. ", "그래서 문장 경계로 내려가야 한다.\n\n끝."], (
        f"큰 문단만 다음 구분자(문장)로 더 나누고, 작은 조각은 다시 합칩니다: {got}"
    )

    assert recursive_split("가나다라마바사아자차", 4) == ["가나다라", "마바사아", "자차"], "어떤 구분자도 없으면 글자 단위로 자릅니다"
    words = "하나 둘 셋 넷 다섯 여섯 일곱"
    assert recursive_split(words, 7) == ["하나 둘 셋 ", "넷 다섯 ", "여섯 일곱"], f"문장 구분자가 없으면 띄어쓰기로 내려갑니다: {recursive_split(words, 7)}"
    assert recursive_split("a-b-c-d", 3, ["-", ""]) == ["a-", "b-", "c-d"], "separators 인자를 사용하세요"

    for size in [40, 90, 200, 500, 5000]:
        cs = recursive_split(policy, size)
        assert cs and all(0 < len(c) <= size for c in cs), f"모든 조각은 chunk_size({size}) 이하여야 합니다. 최대 {max(map(len, cs))}자"
        assert "".join(cs) == policy, f"조각을 이어 붙이면 원문이 되어야 합니다 (chunk_size={size})"
    cs = recursive_split(policy, 200)
    sentences = [s.strip() for s in re.split(r"(?<=[.])\s+|\n+", policy) if len(s.strip()) > 10]
    cut = [s for s in sentences if not any(s in c for c in cs)]
    assert not cut, f"200자 제한에서는 어떤 문장도 중간에서 잘리지 않아야 합니다. 잘린 문장: {cut[:2]}"
    assert len(cs) <= 10, f"작은 조각을 다시 합치지 않은 것 같습니다. 200자 제한에서 조각이 {len(cs)}개입니다 (10개 이하여야 합니다)"

    print("✅ 모든 테스트 통과!")
