"""제약 디코딩: 날짜 형식 YYYY-MM-DD를 문자 단위 상태로 강제합니다.

제약 없는 greedy는 2026-13-45 를 만들지만, 제약 디코더는
매 위치에서 '아직 유효한 날짜로 완성될 수 있는 문자'만 허용합니다.
"""

import datetime

CHARS = list("0123456789-")
TARGET = "2026-13-45"          # 일부러 잘못된 월·일
NAMES = "".join(CHARS)


def base_logits(step):
    """TARGET 의 step번째 문자를 가장 선호하는 로짓."""
    logits = [-3.0] * len(CHARS)
    if step < len(TARGET):
        logits[CHARS.index(TARGET[step])] = 5.0
        # 두 번째 선호: 숫자 2, 1, 0, 3 순
        for rank, ch in enumerate("2103"):
            if logits[CHARS.index(ch)] < 0:
                logits[CHARS.index(ch)] = 2.0 - rank * 0.5
    return logits


def valid_prefix(p):
    if len(p) > 10:
        return False
    if len(p) >= 5 and p[4] != "-":
        return False
    if len(p) >= 8 and p[7] != "-":
        return False
    for i, ch in enumerate(p):
        if i in (4, 7):
            continue
        if ch not in "0123456789":
            return False
    if len(p) >= 6 and p[5] not in "01":
        return False
    if len(p) >= 7:
        month = int(p[5:7])
        if not 1 <= month <= 12:
            return False
    if len(p) >= 9 and p[8] not in "0123":
        return False
    if len(p) == 10:
        try:
            datetime.date(int(p[:4]), int(p[5:7]), int(p[8:10]))
        except ValueError:
            return False
    return True


def decode(constrained):
    out = ""
    for step in range(10):
        logits = base_logits(step)
        if constrained:
            allowed = [i for i, ch in enumerate(CHARS) if valid_prefix(out + ch)]
            if not allowed:
                break
            pick = max(allowed, key=lambda i: logits[i])
        else:
            pick = max(range(len(CHARS)), key=lambda i: logits[i])
        out += CHARS[pick]
    return out


free = decode(False)
locked = decode(True)


def is_date(s):
    try:
        datetime.date(int(s[:4]), int(s[5:7]), int(s[8:10]))
        return len(s) == 10 and s[4] == "-" and s[7] == "-"
    except (ValueError, IndexError):
        return False


print("문자 집합:", NAMES)
print("제약 없음 :", free, "유효한 날짜인가:", is_date(free))
print("제약 있음 :", locked, "유효한 날짜인가:", is_date(locked))
print("\n제약 디코더가 매 스텝 허용한 문자 수:")
for step in range(10):
    prefix = locked[:step]
    allowed = [ch for ch in CHARS if valid_prefix(prefix + ch)]
    print(f"  {step}: {''.join(allowed)}")
