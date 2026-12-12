// 실습: 릴리스 준비 검사 — SemVer 호환성과 워크스페이스 빌드 순서
//
// 아래 함수를 완성하면 자가 채점이 통과합니다. 채점 구역은 바꾸지 마세요.
//
// 1. Version::parse
//    - "major.minor.patch" 세 조각을 u64 로 읽습니다.
//    - 앞뒤 공백은 허용하고, 조각 수가 다르거나 숫자가 아니면 Err.
// 2. caret_matches(current, required)
//    - current >= required 이고 caret 요구사항을 만족하면 true 입니다.
//    - required.major > 0 이면 major 가 같아야 합니다. (^1.2.3 → <2.0.0)
//    - required.major == 0 && required.minor > 0 이면 minor 가 같아야 합니다. (^0.2.3 → <0.3.0)
//    - required 가 0.0.x 이면 patch 까지 같아야 합니다. (^0.0.3 → =0.0.3)
// 3. build_order
//    - 의존성이 먼저 오도록 위상 정렬합니다.
//    - 같은 깊이/독립 패키지는 입력 순서를 지킵니다.
//    - 이름이 중복되면 Err("... 중복 ...").
//    - 없는 의존성은 Err(없는 이름 포함), 순환은 Err("순환" 포함).
//    - 빈 목록은 빈 Vec 입니다.

use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Version {
    major: u64,
    minor: u64,
    patch: u64,
}

impl Version {
    fn parse(raw: &str) -> Result<Self, String> {
        // TODO: 세 조각을 파싱하세요.
        let _ = raw;
        Err(String::from("아직 구현되지 않았습니다"))
    }
}

fn caret_matches(current: Version, required: Version) -> bool {
    // TODO: caret 규칙
    let _ = (current, required);
    false
}

#[derive(Debug, Clone)]
struct Package {
    name: &'static str,
    deps: &'static [&'static str],
}

fn build_order(packages: &[Package]) -> Result<Vec<String>, String> {
    // TODO: 위상 정렬 + 중복/없는 의존성/순환 검출
    let _ = packages;
    Err(String::from("아직 구현되지 않았습니다"))
}

fn v(major: u64, minor: u64, patch: u64) -> Version {
    Version { major, minor, patch }
}

fn main() {
    // ---- 자가 채점
    assert_eq!(Version::parse("1.2.3"), Ok(v(1, 2, 3)), "기본 파싱");
    assert_eq!(Version::parse(" 0.4.0 "), Ok(v(0, 4, 0)), "공백 허용");
    assert!(Version::parse("1.2").is_err(), "조각 2개는 오류");
    assert!(Version::parse("1.2.3.4").is_err(), "조각 4개는 오류");
    assert!(Version::parse("a.2.3").is_err(), "숫자가 아니면 오류");

    assert!(caret_matches(v(1, 2, 3), v(1, 2, 3)), "^1.2.3 은 자기 자신");
    assert!(caret_matches(v(1, 9, 0), v(1, 2, 3)), "^1.2.3 은 1.x");
    assert!(!caret_matches(v(2, 0, 0), v(1, 2, 3)), "^1.2.3 은 2.0.0 불가");
    assert!(!caret_matches(v(1, 2, 2), v(1, 2, 3)), "요구보다 낮으면 불가");

    assert!(caret_matches(v(0, 2, 9), v(0, 2, 3)), "^0.2.3 은 0.2.x");
    assert!(!caret_matches(v(0, 3, 0), v(0, 2, 3)), "^0.2.3 은 0.3.0 불가");
    assert!(caret_matches(v(0, 0, 3), v(0, 0, 3)), "^0.0.3 은 자기 자신");
    assert!(!caret_matches(v(0, 0, 4), v(0, 0, 3)), "^0.0.3 은 patch 고정");

    let packages = [
        Package { name: "api", deps: &["core", "storage"] },
        Package { name: "core", deps: &[] },
        Package { name: "storage", deps: &["core"] },
        Package { name: "macros", deps: &[] },
    ];
    assert_eq!(
        build_order(&packages).unwrap(),
        vec!["core", "storage", "api", "macros"],
        "의존성 우선, 독립 패키지는 입력 순서"
    );

    let independent = [
        Package { name: "zeta", deps: &[] },
        Package { name: "alpha", deps: &[] },
    ];
    assert_eq!(build_order(&independent).unwrap(), vec!["zeta", "alpha"], "입력 순서 유지");
    assert!(build_order(&[]).unwrap().is_empty(), "빈 목록");

    let duplicate = [
        Package { name: "app", deps: &[] },
        Package { name: "app", deps: &[] },
    ];
    assert!(build_order(&duplicate).unwrap_err().contains("중복"), "중복 이름");

    let unknown = [Package { name: "app", deps: &["ghost"] }];
    assert!(build_order(&unknown).unwrap_err().contains("ghost"), "없는 의존성");

    let cyclic = [
        Package { name: "a", deps: &["b"] },
        Package { name: "b", deps: &["a"] },
    ];
    assert!(build_order(&cyclic).unwrap_err().contains("순환"), "순환 검출");

    let self_cycle = [Package { name: "a", deps: &["a"] }];
    assert!(build_order(&self_cycle).unwrap_err().contains("순환"), "자기 의존성");

    println!("✅ 모든 테스트 통과!");
}
