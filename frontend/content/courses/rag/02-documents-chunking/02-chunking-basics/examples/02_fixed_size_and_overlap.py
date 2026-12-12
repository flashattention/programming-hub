"""고정 크기 청킹과 겹침 — 가장 단순한 방법이 어디서 잘못 자르는지, 겹침이 무엇을 구해 주는지 본다."""

import re
from pathlib import Path

text = Path("data/policy.txt").read_text(encoding="utf-8")


def fixed_chunks(text: str, size: int, overlap: int = 0) -> list[str]:
    """size 글자씩 자른다. 다음 조각은 앞 조각의 끝 overlap 글자를 다시 포함하며 시작한다."""
    if not 0 <= overlap < size:
        raise ValueError("overlap 은 0 이상이고 size 보다 작아야 합니다")
    step = size - overlap  # 한 번에 앞으로 나아가는 거리
    chunks = []
    for start in range(0, len(text), step):
        chunks.append(text[start : start + size])
        if start + size >= len(text):  # 끝까지 담았으면 멈춘다 (꼬리 조각이 중복으로 생기지 않게)
            break
    return chunks


def show(chunks: list[str], upto: int = 4) -> None:
    for i, c in enumerate(chunks[:upto]):
        one_line = c.replace("\n", "⏎")
        print(f"   [{i}] {one_line[:34]} … {one_line[-34:]}")
    if len(chunks) > upto:
        print(f"   … (전체 {len(chunks)}개)")


# ------------------------------------------------------------ 1. 겹침 없이 200자씩
plain = fixed_chunks(text, size=200)
print(f"[1] 200자 고정, 겹침 없음 → {len(plain)}개")
show(plain)
print("    조각의 처음과 끝을 보라. 문장 한가운데, 낱말 한가운데에서 잘린다.")

# ------------------------------------------------------------ 2. 경계에 걸린 문장 세기
# 문서의 모든 문장에 대해 '어느 한 조각 안에 온전히 들어 있는가'를 센다.
sentences = [s.strip() for s in re.split(r"(?<=[.])\s+|\n+", text) if len(s.strip()) > 10]


def broken(chunks: list[str]) -> list[str]:
    return [s for s in sentences if not any(s in c for c in chunks)]


print(f"\n[2] 문장 {len(sentences)}개 중 조각 경계에서 갈라진 문장 (한 조각 안에 온전히 있어야 검색되고 읽힌다)")
for size, overlap in [(200, 0), (200, 20), (200, 40), (200, 80)]:
    chunks = fixed_chunks(text, size, overlap)
    lost = broken(chunks)
    total = sum(len(c) for c in chunks)
    print(f"    size={size} overlap={overlap:>2} → 조각 {len(chunks):>2}개, 저장 글자 {total:>5} ({total / len(text):.2f}배), 갈라진 문장 {len(lost)}개")
    for s in lost[:3]:
        print(f"        ✗ ({len(s):>3}자) {s[:44]}{'…' if len(s) > 44 else ''}")

# ------------------------------------------------------------ 3. 겹침이 하는 일
ov = fixed_chunks(text, 200, 40)
print("\n[3] 겹침 40자: 앞 조각의 끝 40자가 다음 조각의 처음에 다시 나온다")
print("    조각0 의 끝  :", repr(ov[0][-40:]))
print("    조각1 의 처음:", repr(ov[1][:40]))
print(f"    같은가? {ov[0][-40:] == ov[1][:40]}")

print("""
[4] 정리
 - 고정 크기 청킹은 구현이 가장 쉽고 조각 크기가 일정하다. 하지만 글의 뜻과 무관하게 자른다.
 - 겹침은 경계에 걸린 내용이 적어도 한 조각에는 온전히 담기도록 하는 보험이다.
   겹침보다 긴 문장이 경계에 걸리면 여전히 갈라진다. 겹침은 문제를 줄일 뿐 없애지 못한다.
 - 겹침의 값: 저장할 글자와 임베딩할 양이 늘고, 검색 결과에 거의 같은 조각이 나란히 올라온다.
 - 보통 조각 크기의 10~20% 를 겹침으로 둔다. 더 나은 방법은 '자를 곳을 고르는 것'이다 → 다음 예제.""")
