// 정답: 릴리스 준비 검사 — SemVer 호환성과 워크스페이스 빌드 순서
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
        let parts: Vec<&str> = raw.trim().split('.').collect();
        if parts.len() != 3 {
            return Err(format!("major.minor.patch 세 조각이 필요합니다: {raw:?}"));
        }
        let major = parts[0]
            .parse::<u64>()
            .map_err(|e| format!("major 를 읽을 수 없습니다: {e}"))?;
        let minor = parts[1]
            .parse::<u64>()
            .map_err(|e| format!("minor 를 읽을 수 없습니다: {e}"))?;
        let patch = parts[2]
            .parse::<u64>()
            .map_err(|e| format!("patch 를 읽을 수 없습니다: {e}"))?;
        Ok(Self { major, minor, patch })
    }
}

fn caret_matches(current: Version, required: Version) -> bool {
    if current < required {
        return false;
    }
    if required.major > 0 {
        current.major == required.major
    } else if required.minor > 0 {
        current.major == 0 && current.minor == required.minor
    } else {
        current == required
    }
}

#[derive(Debug, Clone)]
struct Package {
    name: &'static str,
    deps: &'static [&'static str],
}

fn build_order(packages: &[Package]) -> Result<Vec<String>, String> {
    let mut index: HashMap<&str, usize> = HashMap::new();
    for (i, package) in packages.iter().enumerate() {
        if index.insert(package.name, i).is_some() {
            return Err(format!("크레이트 이름이 중복되었습니다: {}", package.name));
        }
    }

    let mut state = vec![0u8; packages.len()]; // 0=미방문, 1=방문 중, 2=완료
    let mut order = Vec::new();
    let mut stack = Vec::new();

    fn visit(
        i: usize,
        packages: &[Package],
        index: &HashMap<&str, usize>,
        state: &mut [u8],
        order: &mut Vec<String>,
        stack: &mut Vec<&'static str>,
    ) -> Result<(), String> {
        match state[i] {
            2 => return Ok(()),
            1 => {
                let name = packages[i].name;
                let start = stack.iter().position(|item| *item == name).unwrap_or(0);
                let path = stack[start..].join(" → ");
                return Err(format!("의존성 순환이 있습니다: {path} → {name}"));
            }
            _ => {}
        }

        state[i] = 1;
        stack.push(packages[i].name);

        for dep in packages[i].deps {
            let Some(&dep_i) = index.get(dep) else {
                return Err(format!(
                    "{} 이(가) 알 수 없는 크레이트 {} 에 의존합니다",
                    packages[i].name, dep
                ));
            };
            visit(dep_i, packages, index, state, order, stack)?;
        }

        stack.pop();
        state[i] = 2;
        order.push(packages[i].name.to_string());
        Ok(())
    }

    for i in 0..packages.len() {
        visit(i, packages, &index, &mut state, &mut order, &mut stack)?;
    }
    Ok(order)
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
