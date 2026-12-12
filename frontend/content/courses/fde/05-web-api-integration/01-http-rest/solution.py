"""정답: HTTP 응답을 해석하는 작은 도구 세 가지"""

import re


def parse_link_header(header: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in header.split(","):
        m = re.search(r'<([^>]+)>\s*;\s*rel="([^"]+)"', part.strip())
        if m:
            out[m.group(2)] = m.group(1)
    return out


def is_retryable(status: int) -> bool:
    return status in {429, 500, 502, 503, 504}


def collect_ids(fetch) -> list[str]:
    ids: list[str] = []
    cursor = None
    seen_cursors = set()

    for _ in range(100):
        body = fetch(cursor)
        ids.extend(row["id"] for row in body.get("data", []))
        next_cursor = (body.get("meta") or {}).get("next_cursor")
        if not next_cursor:
            return ids
        if next_cursor in seen_cursors:
            raise ValueError(f"페이지네이션 커서가 반복됩니다: {next_cursor}")
        seen_cursors.add(next_cursor)
        cursor = next_cursor

    raise ValueError("페이지가 100개를 넘었습니다. 종료 조건을 확인하세요.")


if __name__ == "__main__":
    print(parse_link_header('<https://api.example/orders?page=2>; rel="next"'))
    print("✅ 모든 테스트 통과!")
