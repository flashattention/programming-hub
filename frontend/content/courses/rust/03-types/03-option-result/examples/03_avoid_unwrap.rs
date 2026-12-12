// unwrap 없이 실패를 다루는 코드: ok_or, let else, unwrap_or_else, ?
// main 이 Result 를 반환하면 ? 로 끝까지 전파하고, 실패 시 종료 코드가 1이 됩니다.

use std::collections::HashMap;

#[derive(Debug)]
struct Config {
    host: String,
    port: u16,
    timeout_secs: u64,
}

fn required<'a>(map: &'a HashMap<String, String>, key: &str) -> Result<&'a str, String> {
    map.get(key)
        .map(String::as_str)
        .ok_or_else(|| format!("설정이 없습니다: {key}"))
}

fn parse_port(raw: &str) -> Result<u16, String> {
    let port: u16 = raw
        .parse()
        .map_err(|_| format!("port 가 숫자가 아닙니다: {raw}"))?;
    if port == 0 {
        return Err(String::from("port 는 1 이상이어야 합니다"));
    }
    Ok(port)
}

fn parse_timeout(raw: &str) -> Result<u64, String> {
    let Ok(value) = raw.parse::<u64>() else {
        return Err(format!("timeout 이 숫자가 아닙니다: {raw}"));
    };
    if !(1..=300).contains(&value) {
        return Err(format!("timeout 은 1..=300초여야 합니다: {value}"));
    }
    Ok(value)
}

fn load(map: &HashMap<String, String>) -> Result<Config, String> {
    let host = required(map, "host")?;
    let port = parse_port(required(map, "port")?)?;
    let timeout_secs = parse_timeout(required(map, "timeout")?)?;
    Ok(Config { host: host.to_string(), port, timeout_secs })
}

fn main() -> Result<(), String> {
    // 1) 정상 설정
    let mut raw = HashMap::new();
    raw.insert(String::from("host"), String::from("api.example.com"));
    raw.insert(String::from("port"), String::from("8080"));
    raw.insert(String::from("timeout"), String::from("30"));

    let config = load(&raw)?;
    println!("1) 설정: {config:?}");

    // 2) 누락된 키: ok_or_else 가 에러를 만듭니다.
    let mut broken = raw.clone();
    broken.remove("port");
    println!("2) 누락 = {:?}", load(&broken));

    // 3) 잘못된 값
    let mut bad_port = raw.clone();
    bad_port.insert(String::from("port"), String::from("0"));
    println!("3) port 0 = {:?}", load(&bad_port));

    // 4) unwrap_or_else 로 기본값. 실패 이유는 로그로 남깁니다.
    let port = parse_port("abc").unwrap_or_else(|err| {
        eprintln!("4) 기본 port 사용: {err}");
        8080
    });
    println!("   port = {port}");

    // 5) expect 는 불변식이 깨졌을 때만. 여기서는 상수라 항상 성공합니다.
    const DEFAULT_TIMEOUT: &str = "30";
    let fallback: u64 = DEFAULT_TIMEOUT
        .parse()
        .expect("DEFAULT_TIMEOUT 은 컴파일 시점에 유효한 숫자여야 합니다");
    println!("5) 기본 timeout = {fallback}");

    // 6) Option 을 Result 로 승격
    let maybe: Option<u16> = None;
    let promoted = maybe.ok_or_else(|| String::from("값이 없습니다"));
    println!("6) ok_or_else = {promoted:?}");

    Ok(())
}
