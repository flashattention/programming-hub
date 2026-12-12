// ? 연산자와 From 변환, 수동 에러 타입, source 체인
// 표준 라이브러리만으로 도메인 에러를 만들고 main 에서 Result 를 반환합니다.

use std::collections::HashMap;
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Missing(String),
    Empty(String),
    InvalidPort(String),
    InvalidTimeout(String),
    Number(ParseIntError),
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::Missing(key) => write!(f, "설정이 없습니다: {key}"),
            ConfigError::Empty(key) => write!(f, "설정이 비어 있습니다: {key}"),
            ConfigError::InvalidPort(value) => write!(f, "port 가 올바르지 않습니다: {value}"),
            ConfigError::InvalidTimeout(value) => write!(f, "timeout 이 올바르지 않습니다: {value}"),
            ConfigError::Number(error) => write!(f, "숫자 변환 실패: {error}"),
        }
    }
}

impl Error for ConfigError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            ConfigError::Number(error) => Some(error),
            _ => None,
        }
    }
}

// ? 가 ParseIntError 를 ConfigError 로 바꿀 수 있게 합니다.
impl From<ParseIntError> for ConfigError {
    fn from(error: ParseIntError) -> Self {
        ConfigError::Number(error)
    }
}

#[derive(Debug)]
struct Config {
    host: String,
    port: u16,
    timeout_secs: u64,
}

fn required<'a>(map: &'a HashMap<String, String>, key: &str) -> Result<&'a str, ConfigError> {
    let value = map
        .get(key)
        .map(String::as_str)
        .ok_or_else(|| ConfigError::Missing(key.to_string()))?;
    if value.trim().is_empty() {
        return Err(ConfigError::Empty(key.to_string()));
    }
    Ok(value.trim())
}

fn parse_port(raw: &str) -> Result<u16, ConfigError> {
    let port: u16 = raw.trim().parse()?; // From<ParseIntError>
    if port == 0 {
        return Err(ConfigError::InvalidPort(raw.to_string()));
    }
    Ok(port)
}

fn parse_timeout(raw: &str) -> Result<u64, ConfigError> {
    let timeout: u64 = raw.trim().parse()?;
    if !(1..=300).contains(&timeout) {
        return Err(ConfigError::InvalidTimeout(raw.to_string()));
    }
    Ok(timeout)
}

fn load(map: &HashMap<String, String>) -> Result<Config, ConfigError> {
    let host = required(map, "host")?;
    let port = parse_port(required(map, "port")?)?;
    let timeout_secs = parse_timeout(required(map, "timeout")?)?;
    Ok(Config { host: host.to_string(), port, timeout_secs })
}

fn print_chain(error: &dyn Error) {
    eprintln!("  오류: {error}");
    let mut source = error.source();
    while let Some(cause) = source {
        eprintln!("  원인: {cause}");
        source = cause.source();
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut raw = HashMap::new();
    raw.insert(String::from("host"), String::from("api.example.com"));
    raw.insert(String::from("port"), String::from("8080"));
    raw.insert(String::from("timeout"), String::from("30"));

    // 1) 정상 경로
    let config = load(&raw)?;
    println!("1) {config:?}");

    // 2) 누락
    let mut missing = raw.clone();
    missing.remove("host");
    match load(&missing) {
        Ok(_) => println!("2) 예상 밖 성공"),
        Err(error) => {
            println!("2) 실패: {error}");
            print_chain(&error);
        }
    }

    // 3) 빈 값과 범위 오류
    for (key, value) in [("port", ""), ("port", "0"), ("timeout", "301")] {
        let mut broken = raw.clone();
        broken.insert(String::from(key), String::from(value));
        println!("3) {key}={value:?} → {:?}", load(&broken));
    }

    // 4) 숫자 변환 실패: source 체인에 ParseIntError 가 남습니다.
    let error = parse_port("abc").unwrap_err();
    println!("4) Display: {error}");
    println!("   source: {:?}", error.source().map(|e| e.to_string()));

    // 5) main 이 Result 를 반환하므로 ? 로 끝까지 전파할 수 있습니다.
    let mut good = raw.clone();
    good.insert(String::from("timeout"), String::from("300"));
    let edge = load(&good)?;
    println!("5) timeout 경계값: {}", edge.timeout_secs);

    Ok(())
}
