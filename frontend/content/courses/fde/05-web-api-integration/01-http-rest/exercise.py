"""과제: HTTP 응답을 해석하는 작은 도구 세 가지를 완성하세요.

- parse_link_header: `Link` 헤더를 {rel: url} 로 파싱
- is_retryable: 재시도해 볼 만한 상태 코드인지 판단
- collect_ids: 커서 페이지네이션을 끝까지 따라가며 id 수집

실행: python exercise.py
정답: solution.py
"""


def parse_link_header(header: str) -> dict[str, str]:
    """예: '<https://a?page=2>; rel="next", <https://a?page=9>; rel="last"'
    -> {"next": "https://a?page=2", "last": "https://a?page=9"}
    """
    # TODO 1: 쉼표로 나누고, <...> 안의 URL 과 rel="..." 값을 추출하세요.
    return {}


def is_retryable(status: int) -> bool:
    """429, 500, 502, 503, 504 는 제한적 재시도 대상이다."""
    # TODO 2: 재시도 가능한 코드 집합을 만들어 반환하세요.
    return False


def collect_ids(fetch) -> list[str]:
    """fetch(cursor) -> {"data": [{"id": ...}], "meta": {"next_cursor": ...}}

    next_cursor 가 없을 때까지 반복해 id 를 모읍니다.
    - 최대 100페이지
    - 같은 커서가 반복되면 ValueError
    """
    # TODO 3: cursor=None 으로 시작해 페이지를 따라가세요.
    return []


if __name__ == "__main__":
    try:
        parsed = parse_link_header(
            '<https://api.example/orders?page=2>; rel="next", '
            '<https://api.example/orders?page=9>; rel="last"'
        )
        assert parsed == {
            "next": "https://api.example/orders?page=2",
            "last": "https://api.example/orders?page=9",
        }, f"Link 파싱 결과가 다릅니다: {parsed}"

        assert is_retryable(429) and is_retryable(500) and is_retryable(503) and is_retryable(504)
        assert not is_retryable(400) and not is_retryable(401) and not is_retryable(404) and not is_retryable(409)

        pages = {
            None: {"data": [{"id": "1"}, {"id": "2"}], "meta": {"next_cursor": "c1"}},
            "c1": {"data": [{"id": "3"}], "meta": {"next_cursor": "c2"}},
            "c2": {"data": [{"id": "4"}], "meta": {"next_cursor": None}},
        }
        seen = []

        def fetch(cursor):
            seen.append(cursor)
            return pages[cursor]

        ids = collect_ids(fetch)
        assert ids == ["1", "2", "3", "4"], f"수집한 id 가 다릅니다: {ids}"
        assert seen == [None, "c1", "c2"], f"커서 순서가 다릅니다: {seen}"

        def bad_fetch(cursor):
            return {"data": [], "meta": {"next_cursor": "same"}}

        try:
            collect_ids(bad_fetch)
        except ValueError:
            pass
        else:
            raise AssertionError("같은 커서가 반복되면 ValueError 를 내야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
