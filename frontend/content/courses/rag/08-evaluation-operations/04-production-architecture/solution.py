"""실습: 문서 상태 전이·별칭 전환·헬스체크

1. transition(state, event) -> str
   상태 전이 규칙:
   - received + parse  -> parsed
   - parsed + chunk    -> chunked
   - chunked + embed   -> embedded
   - embedded + index  -> indexed
   - indexed 가 아닌 상태에서 fail -> failed
   그 밖의 조합은 ValueError("허용되지 않은 전이") 를 발생시킨다.

2. switch_alias(aliases, name, version, available) -> dict
   aliases 를 복사해 name 별칭을 version 으로 바꾼 새 딕셔너리를 돌려준다.
   version 이 available 에 없으면 KeyError(version) 을 발생시킨다.
   원본 aliases 는 바꾸지 않는다.

3. health_check(state, min_ratio=0.99, max_stale=3600, max_error=0.01, max_dead=10)
      -> list[str]
   다음 순서로 문제를 수집한다.
   - active_count < expected_count * min_ratio → "문서 수 부족"
   - stale_seconds > max_stale → "인덱스가 오래됨"
   - error_rate > max_error → "검색 오류율 높음"
   - dead_letter > max_dead → "데드레터 증가"
"""


def transition(state: str, event: str) -> str:
    rules = {
        ("received", "parse"): "parsed",
        ("parsed", "chunk"): "chunked",
        ("chunked", "embed"): "embedded",
        ("embedded", "index"): "indexed",
    }
    if (state, event) in rules:
        return rules[(state, event)]
    if event == "fail" and state != "indexed":
        return "failed"
    raise ValueError("허용되지 않은 전이")


def switch_alias(aliases: dict, name: str, version: str, available: set[str]) -> dict:
    if version not in available:
        raise KeyError(version)
    updated = dict(aliases)
    updated[name] = version
    return updated


def health_check(
    state: dict,
    min_ratio: float = 0.99,
    max_stale: int = 3600,
    max_error: float = 0.01,
    max_dead: int = 10,
) -> list[str]:
    issues = []
    if state["active_count"] < state["expected_count"] * min_ratio:
        issues.append("문서 수 부족")
    if state["stale_seconds"] > max_stale:
        issues.append("인덱스가 오래됨")
    if state["error_rate"] > max_error:
        issues.append("검색 오류율 높음")
    if state["dead_letter"] > max_dead:
        issues.append("데드레터 증가")
    return issues


if __name__ == "__main__":
    print(transition("received", "parse"))
    print(switch_alias({"rag_active": "v1"}, "rag_active", "v2", {"v1", "v2"}))
    print(health_check({"active_count": 1000, "expected_count": 1000, "stale_seconds": 300, "error_rate": 0.0, "dead_letter": 0}))

    # ------------------------------------------------------------------ 자가 채점
    assert transition("received", "parse") == "parsed", "received + parse"
    assert transition("parsed", "chunk") == "chunked", "parsed + chunk"
    assert transition("chunked", "embed") == "embedded", "chunked + embed"
    assert transition("embedded", "index") == "indexed", "embedded + index"
    assert transition("parsed", "fail") == "failed", "실패 전이"
    assert transition("failed", "fail") == "failed", "실패 상태에서도 실패 전이 가능"
    for bad in [("received", "index"), ("indexed", "parse"), ("indexed", "fail")]:
        try:
            transition(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"허용되지 않은 전이는 ValueError 여야 합니다: {bad}")

    aliases = {"rag_active": "v1", "rag_canary": "v1"}
    updated = switch_alias(aliases, "rag_active", "v2", {"v1", "v2"})
    assert updated == {"rag_active": "v2", "rag_canary": "v1"}, f"별칭만 바뀌어야 합니다: {updated}"
    assert aliases == {"rag_active": "v1", "rag_canary": "v1"}, "원본을 바꾸지 않는다"
    try:
        switch_alias(aliases, "rag_active", "v9", {"v1", "v2"})
    except KeyError:
        pass
    else:
        raise AssertionError("없는 버전은 KeyError 여야 합니다")

    ok = {"active_count": 1000, "expected_count": 1000, "stale_seconds": 300, "error_rate": 0.0, "dead_letter": 0}
    assert health_check(ok) == [], "정상 상태는 문제 없음"
    assert health_check({**ok, "active_count": 980}) == ["문서 수 부족"], "문서 수 부족"
    assert health_check({**ok, "stale_seconds": 7200}) == ["인덱스가 오래됨"], "신선도"
    assert health_check({**ok, "error_rate": 0.05}) == ["검색 오류율 높음"], "오류율"
    assert health_check({**ok, "dead_letter": 30}) == ["데드레터 증가"], "데드레터"
    many = health_check({**ok, "active_count": 900, "stale_seconds": 7200, "error_rate": 0.05, "dead_letter": 30})
    assert many == ["문서 수 부족", "인덱스가 오래됨", "검색 오류율 높음", "데드레터 증가"], f"문제 순서: {many}"
    assert health_check({**ok, "active_count": 990}) == [], "경계값 0.99 는 통과"

    print("✅ 모든 테스트 통과!")
