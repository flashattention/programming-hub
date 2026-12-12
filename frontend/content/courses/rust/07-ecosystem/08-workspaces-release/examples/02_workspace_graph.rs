// 워크스페이스의 크레이트 의존 그래프를 위상 정렬해 빌드/게시 순서를 구합니다.
//
// 실제 cargo 는 의존 그래프와 feature 해석까지 고려하지만,
// 여기서는 "의존성 없는 크레이트부터"라는 핵심 규칙만 구현합니다.

#[derive(Debug, Clone)]
struct Package {
    name: &'static str,
    deps: &'static [&'static str],
}

fn build_order(packages: &[Package]) -> Result<Vec<String>, String> {
    let mut index = std::collections::HashMap::new();
    for (i, package) in packages.iter().enumerate() {
        index.insert(package.name, i);
    }

    let mut state = vec![0u8; packages.len()]; // 0=미방문, 1=방문 중, 2=완료
    let mut order = Vec::new();
    let mut stack = Vec::new();

    fn visit(
        i: usize,
        packages: &[Package],
        index: &std::collections::HashMap<&str, usize>,
        state: &mut [u8],
        order: &mut Vec<String>,
        stack: &mut Vec<&'static str>,
    ) -> Result<(), String> {
        match state[i] {
            2 => return Ok(()),
            1 => {
                stack.push(packages[i].name);
                return Err(format!("의존성 순환이 있습니다: {}", stack.join(" → ")));
            }
            _ => {}
        }

        state[i] = 1;
        stack.push(packages[i].name);

        for dep in packages[i].deps {
            let Some(&dep_i) = index.get(dep) else {
                return Err(format!("{} 이(가) 알 수 없는 크레이트 {} 에 의존합니다", packages[i].name, dep));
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

fn main() {
    let packages = [
        Package { name: "api", deps: &["core", "storage"] },
        Package { name: "core", deps: &[] },
        Package { name: "storage", deps: &["core"] },
        Package { name: "macros", deps: &[] },
    ];

    let order = build_order(&packages).expect("순서 계산");
    assert_eq!(order, vec!["core", "storage", "api", "macros"]);

    let cyclic = [
        Package { name: "a", deps: &["b"] },
        Package { name: "b", deps: &["a"] },
    ];
    let error = build_order(&cyclic).unwrap_err();
    assert!(error.contains("순환"), "순환 오류 메시지: {error}");

    let unknown = [Package { name: "a", deps: &["missing"] }];
    let error = build_order(&unknown).unwrap_err();
    assert!(error.contains("missing"), "없는 의존성: {error}");

    println!("빌드 순서: {order:?}");
    println!("✅ 위상 정렬과 순환 검출 확인 완료");
}
