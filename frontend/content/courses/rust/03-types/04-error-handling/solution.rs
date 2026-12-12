// 정답: 설정 로더의 에러 타입과 ? 전파
//
// 아래 함수를 완성하세요. 지금 코드는 컴파일은 되지만 검증이 빠져 있고 에러 분류가
// 틀려서 자가 채점에서 실패합니다. 함수 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. required(map, key) -> Result<&str, ConfigError>
//    키가 없으면 Missing, 값이 공백뿐이면 Empty. 성공하면 앞뒤 공백을 제거한 값.
// 2. parse_port(raw) -> Result<u16, ConfigError>
//    u16 파싱은 ? 와 From 으로 처리합니다(실패 시 Number).
//    0 이면 InvalidPort.
// 3. parse_timeout(raw) -> Result<u64, ConfigError>
//    u64 파싱은 ? 로 처리합니다. 1..=300 밖이면 InvalidTimeout.
// 4. load(map) -> Result<Config, ConfigError>
//    host, port, timeout 을 차례로 읽고 ? 로 전파합니다.
// 5. error_code(err) -> &'static str
//    Missing→"E_MISSING", Empty→"E_EMPTY", InvalidPort→"E_PORT",
//    InvalidTimeout→"E_TIMEOUT", Number→"E_PARSE".
// 6. Display 와 Error::source 를 구현하세요.
//    Number 는 source 로 ParseIntError 를 돌려줍니다.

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
    let value = value.trim();
    if value.is_empty() {
        return Err(ConfigError::Empty(key.to_string()));
    }
    Ok(value)
}

fn parse_port(raw: &str) -> Result<u16, ConfigError> {
    let port: u16 = raw.trim().parse()?;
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

fn error_code(error: &ConfigError) -> &'static str {
    match error {
        ConfigError::Missing(_) => "E_MISSING",
        ConfigError::Empty(_) => "E_EMPTY",
        ConfigError::InvalidPort(_) => "E_PORT",
        ConfigError::InvalidTimeout(_) => "E_TIMEOUT",
        ConfigError::Number(_) => "E_PARSE",
    }
}

fn valid_map() -> HashMap<String, String> {
    let mut map = HashMap::new();
    map.insert(String::from("host"), String::from("api.example.com"));
    map.insert(String::from("port"), String::from("8080"));
    map.insert(String::from("timeout"), String::from("30"));
    map
}

fn main() {
    // ---- 자가 채점
    let config = load(&valid_map()).unwrap();
    assert_eq!(config.host, "api.example.com", "load: host");
    assert_eq!(config.port, 8080, "load: port");
    assert_eq!(config.timeout_secs, 30, "load: timeout");

    let mut missing = valid_map();
    missing.remove("host");
    let err = load(&missing).unwrap_err();
    assert!(matches!(&err, ConfigError::Missing(key) if key == "host"), "required: 없는 키는 Missing");
    assert_eq!(error_code(&err), "E_MISSING", "error_code: Missing");
    assert!(err.to_string().contains("host"), "Display: 누락된 키 이름을 포함하세요");

    let mut empty = valid_map();
    empty.insert(String::from("port"), String::from("   "));
    let err = load(&empty).unwrap_err();
    assert!(matches!(&err, ConfigError::Empty(key) if key == "port"), "required: 공백 값은 Empty");
    assert_eq!(error_code(&err), "E_EMPTY", "error_code: Empty");

    let err = parse_port("0").unwrap_err();
    assert!(matches!(err, ConfigError::InvalidPort(_)), "parse_port: 0은 InvalidPort");
    assert_eq!(error_code(&err), "E_PORT", "error_code: InvalidPort");

    let err = parse_port("abc").unwrap_err();
    assert!(matches!(err, ConfigError::Number(_)), "parse_port: 숫자 아님은 Number");
    assert_eq!(error_code(&err), "E_PARSE", "error_code: Number");
    assert!(err.source().is_some(), "Error::source: Number 는 ParseIntError 를 원인으로 가져야 합니다");

    assert!(matches!(parse_port("65536").unwrap_err(), ConfigError::Number(_)), "parse_port: u16 범위를 넘으면 Number");
    assert_eq!(parse_port("65535").unwrap(), 65535, "parse_port: u16 최댓값");

    assert!(matches!(parse_timeout("0").unwrap_err(), ConfigError::InvalidTimeout(_)), "parse_timeout: 0 거부");
    assert!(matches!(parse_timeout("301").unwrap_err(), ConfigError::InvalidTimeout(_)), "parse_timeout: 301 거부");
    assert_eq!(parse_timeout("1").unwrap(), 1, "parse_timeout: 1 허용");
    assert_eq!(parse_timeout("300").unwrap(), 300, "parse_timeout: 300 허용");
    assert!(matches!(parse_timeout("abc").unwrap_err(), ConfigError::Number(_)), "parse_timeout: 숫자 아님은 Number");

    let mut no_timeout = valid_map();
    no_timeout.remove("timeout");
    assert_eq!(error_code(&load(&no_timeout).unwrap_err()), "E_MISSING", "load: timeout 누락도 Missing");

    println!("✅ 모든 테스트 통과!");
}
