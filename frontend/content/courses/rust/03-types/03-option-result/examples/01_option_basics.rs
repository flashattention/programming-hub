// Option: 값이 없을 수 있음을 타입으로 표현하기
// match, map, and_then, filter, unwrap_or, as_deref, take, flatten, ? 를 확인합니다.

#[derive(Debug, Clone)]
struct Service {
    name: String,
    timeout_ms: Option<u64>,
    owner_email: Option<String>,
    replicas: Option<u32>,
}

fn find_service<'a>(services: &'a [Service], name: &str) -> Option<&'a Service> {
    services.iter().find(|s| s.name == name)
}

// 없으면 기본 3초, 0 이하는 잘못된 설정으로 보고 기본값을 씁니다.
fn effective_timeout(service: &Service) -> u64 {
    service
        .timeout_ms
        .filter(|ms| *ms > 0)
        .map(|ms| ms / 1000)
        .unwrap_or(3)
}

// Option<String> → Option<&str> → and_then 으로 도메인만 추출
fn owner_domain(service: &Service) -> Option<&str> {
    service
        .owner_email
        .as_deref()
        .and_then(|email| email.split_once('@').map(|(_, domain)| domain))
}

fn first_replicated<'a>(services: &'a [Service]) -> Option<&'a Service> {
    let service = services.iter().find(|s| s.replicas.is_some())?;
    Some(service)
}

fn main() {
    let services = vec![
        Service {
            name: String::from("payment"),
            timeout_ms: Some(2_500),
            owner_email: Some(String::from("kim@example.com")),
            replicas: Some(3),
        },
        Service {
            name: String::from("search"),
            timeout_ms: Some(0),
            owner_email: None,
            replicas: None,
        },
    ];

    // 1) 조회 결과가 Option 입니다.
    match find_service(&services, "payment") {
        Some(service) => println!("1) 찾음: {}", service.name),
        None => println!("1) 없음"),
    }
    println!("   없는 서비스: {:?}", find_service(&services, "mail").map(|s| &s.name));

    // 2) 콤비네이터 체인
    for service in &services {
        println!(
            "2) {} timeout={}s owner={:?}",
            service.name,
            effective_timeout(service),
            owner_domain(service)
        );
    }

    // 3) ? 로 Option 흐름 잇기
    println!("3) 첫 replica 서비스: {:?}", first_replicated(&services).map(|s| &s.name));

    // 4) and_then vs map: 중첩을 피합니다.
    let raw = Some("42");
    let nested = raw.map(|s| s.parse::<u32>()); // Option<Result<u32, _>>
    let flat = raw.and_then(|s| s.parse::<u32>().ok()); // Option<u32>
    println!("4) map={nested:?}, and_then={flat:?}");

    // 5) Option<Option<T>> 는 flatten 으로 평평하게
    let nested_option: Option<Option<u8>> = Some(Some(7));
    println!("5) flatten={:?}", nested_option.flatten());

    // 6) take: &mut Option 에서 값을 꺼내고 None 을 남깁니다.
    let mut pending: Option<String> = Some(String::from("order-1"));
    let taken = pending.take();
    println!("6) 꺼낸 값={taken:?}, 남은 값={pending:?}");

    // 7) as_ref 로 소유권을 유지한 채 빌리기
    let owner: Option<String> = Some(String::from("seo"));
    let borrowed = owner.as_ref();
    println!("7) 빌린 값={:?}", borrowed);
    println!("   소유 값={:?}", owner);

    // 8) or_else 로 대체 Option
    let primary: Option<&str> = None;
    let fallback = primary.or_else(|| Some("default"));
    println!("8) 대체 값={fallback:?}");
}
