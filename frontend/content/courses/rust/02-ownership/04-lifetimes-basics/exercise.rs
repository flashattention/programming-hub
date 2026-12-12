// 실습: 복사 대신 빌려서 돌려주기 — 라이프타임 붙이기
//
// 설정·레코드 문자열을 다루는 네 함수가 있습니다. 지금은 모두 결과를 String 으로 새로 만들어 돌려줘서
// 값은 맞지만, 채점은 "결과가 입력 문자열 안을 가리키는가"(= 복사 없이 빌렸는가)를 검사하므로 실패합니다.
// 반환 타입을 참조(&str)로 바꾸고, 필요한 곳에 라이프타임 'a 를 붙이세요.
//
// 주의: 'a 는 "결과가 실제로 빌려 오는 입력"에만 붙여야 합니다. 관계없는 매개변수에까지 붙이면,
//       채점 코드가 그 매개변수를 짧게 살려 두는 부분에서 E0597 컴파일 오류가 납니다. 그 오류를 읽고 고치세요.
//
// 1. longer(a, b) : 바이트 길이가 더 긴 쪽(같으면 a). 결과는 a 또는 b.
// 2. find_field(record, key) : "id=1042;user=kim;plan=pro" 에서 key 의 값. 없으면 None. 결과는 record 의 일부.
// 3. split_kv(pair) : "region = kr" → ("region", "kr"). 각각 앞뒤 공백 제거. '=' 가 없으면 None.
// 4. first_non_empty(candidates, fallback) : candidates 중 공백만 있는 것이 아닌 첫 번째 값(앞뒤 공백 제거).
//    모두 비었으면 fallback. 결과는 candidates 의 원소 중 하나 또는 fallback 의 일부.
//    힌트: candidates 는 "&str 들을 담은 슬라이스"입니다. 바깥 참조(슬라이스를 빌리는 &)와
//          안쪽 &str 의 라이프타임은 서로 다른 것입니다. 결과는 어느 쪽에서 오나요?

fn longer(a: &str, b: &str) -> String {
    // TODO: 새 String 대신 a 또는 b 를 그대로 돌려주세요 (라이프타임 필요)
    if a.len() >= b.len() { a.to_string() } else { b.to_string() }
}

fn find_field(record: &str, key: &str) -> Option<String> {
    // TODO: record 의 일부를 빌려서 돌려주세요
    for pair in record.split(';') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return Some(v.to_string());
            }
        }
    }
    None
}

fn split_kv(pair: &str) -> Option<(&str, &str)> {
    // 입력 참조가 하나뿐이라 라이프타임을 생략할 수 있습니다: fn split_kv(pair: &str) -> Option<(String, String)> {
    // TODO: 키와 값을 pair 의 조각으로 돌려주세요
    let (k, v) = pair.split_once('=')?; // `?`: None 이면 곧바로 None 을 반환 (3모듈에서 자세히)
    Some((k.trim().to_string(), v.trim().to_string()))
}

fn first_non_empty(candidates: &[&str], fallback: &str) -> String {
    // TODO: 후보 또는 fallback 을 빌려서 돌려주세요. 어느 라이프타임에 묶어야 할까요?
    for c in candidates {
        let t = c.trim();
        if !t.is_empty() {
            return t.to_string();
        }
    }
    fallback.trim().to_string()
}

// part 가 whole 의 메모리 안을 가리키는지 (= whole 을 빌린 조각인지)
fn points_into(part: &str, whole: &str) -> bool {
    whole.as_bytes().as_ptr_range().contains(&part.as_ptr())
}

fn main() {
    // ---- 자가 채점
    // 1. longer
    let saved = String::from("부산광역시 해운대구");
    let typed = String::from("부산");
    let r = longer(&saved, &typed);
    assert_eq!(r, "부산광역시 해운대구", "longer: 더 긴 쪽을 돌려주세요");
    assert!(points_into(&r, &saved), "longer: 결과가 입력 문자열을 가리켜야 합니다. String 을 새로 만들지 말고 &str 을 돌려주세요");
    let r2 = longer("abc", "xyz");
    assert_eq!(r2, "abc", "longer: 길이가 같으면 a");
    assert!(points_into(&longer(&typed, &saved), &saved), "longer: b 가 더 길면 b 를 빌린 참조");

    // 2. find_field — key 는 짧게 살다가 사라집니다. 결과는 record 만 빌려야 합니다.
    let record = String::from("id=1042;user=kim;plan=pro");
    let plan = {
        let key = String::from("plan");
        find_field(&record, &key)
    };
    assert_eq!(plan.as_deref(), Some("pro"), "find_field: plan 의 값은 pro");
    assert!(points_into(plan.as_deref().unwrap(), &record), "find_field: 결과는 record 의 일부를 빌린 참조여야 합니다");
    assert_eq!(find_field(&record, "user").as_deref(), Some("kim"), "find_field: user 의 값");
    assert_eq!(find_field(&record, "email").as_deref(), None, "find_field: 없는 키는 None");
    assert_eq!(find_field("a=1;bad;b=2", "b").as_deref(), Some("2"), "find_field: '=' 가 없는 조각은 건너뛰세요");

    // 3. split_kv
    let line = String::from("  region = kr-seoul ");
    let (k, v) = split_kv(&line).expect("split_kv: '=' 가 있으면 Some");
    assert_eq!((&*k, &*v), ("region", "kr-seoul"), "split_kv: 앞뒤 공백을 제거하세요");
    assert!(points_into(&k, &line) && points_into(&v, &line), "split_kv: 키와 값 모두 입력을 빌린 조각이어야 합니다");
    assert!(split_kv("novalue").is_none(), "split_kv: '=' 가 없으면 None");
    let (k2, v2) = split_kv("retries=3").unwrap();
    assert_eq!((&*k2, &*v2), ("retries", "3"), "split_kv: 공백 없는 입력");

    // 4. first_non_empty — 후보 목록(Vec)은 블록 안에서 사라지지만, 결과는 원소가 가리키는 문자열을 빌립니다.
    let nick = String::from("   ");
    let name = String::from("  김서연 ");
    let chosen = {
        let list = vec![nick.as_str(), name.as_str()];
        first_non_empty(&list, "손님")
    };
    assert_eq!(chosen, "김서연", "first_non_empty: 비어 있지 않은 첫 값(공백 제거)");
    assert!(points_into(&chosen, &name), "first_non_empty: 결과는 원소가 가리키는 문자열을 빌려야 합니다");
    let fb = String::from(" 손님 ");
    let r = first_non_empty(&["", "  "], &fb);
    assert_eq!(r, "손님", "first_non_empty: 모두 비었으면 fallback(공백 제거)");
    assert!(points_into(&r, &fb), "first_non_empty: fallback 도 복사하지 말고 빌리세요");
    assert_eq!(first_non_empty(&[], "x"), "x", "first_non_empty: 빈 목록이면 fallback");

    println!("✅ 모든 테스트 통과!");
}
