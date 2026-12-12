// From/Into, TryFrom/TryInto, FromStr, AsRef, Borrow
// 실패 없는 변환과 실패 가능한 변환을 구분합니다.

use std::borrow::Borrow;
use std::collections::HashMap;
use std::fmt;
use std::num::ParseIntError;
use std::str::FromStr;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Temperature(i32);

impl fmt::Display for Temperature {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}°C", self.0)
    }
}

#[derive(Debug, PartialEq)]
enum TempError {
    Parse(ParseIntError),
    TooCold(i32),
}

// 실패할 수 있으므로 TryFrom
impl TryFrom<i32> for Temperature {
    type Error = TempError;

    fn try_from(value: i32) -> Result<Self, Self::Error> {
        if value < -273 {
            Err(TempError::TooCold(value))
        } else {
            Ok(Temperature(value))
        }
    }
}

// 실패하지 않는 역방향 변환은 From
impl From<Temperature> for i32 {
    fn from(value: Temperature) -> Self {
        value.0
    }
}

impl FromStr for Temperature {
    type Err = TempError;

    fn from_str(raw: &str) -> Result<Self, Self::Err> {
        let cleaned = raw.trim().trim_end_matches(|c| c == 'C' || c == 'c').trim();
        let value: i32 = cleaned.parse().map_err(TempError::Parse)?;
        Temperature::try_from(value)
    }
}

struct UserId(u64);

impl From<u64> for UserId {
    fn from(value: u64) -> Self {
        UserId(value)
    }
}

fn print_name(name: impl AsRef<str>) {
    println!("  이름: {}", name.as_ref());
}

fn main() {
    // 1) TryFrom: 검증된 타입
    println!("1) {:?}", Temperature::try_from(21));
    println!("   {:?}", Temperature::try_from(-274));

    // 2) From: 실패 없는 변환, Into 자동 파생
    let temp = Temperature::try_from(21).unwrap();
    let raw: i32 = temp.into();
    println!("2) i32::from = {raw}");

    let id: UserId = 42u64.into();
    println!("   UserId = {}", id.0);

    // 3) FromStr: parse()
    let parsed: Temperature = " 21c ".parse().unwrap();
    println!("3) parsed = {parsed} / {:?}", "-274".parse::<Temperature>());

    // 4) Display 와 to_string
    println!("4) to_string = {}", temp.to_string());

    // 5) AsRef<str>: &str, String 모두 받습니다.
    println!("5) AsRef:");
    print_name("kim");
    print_name(String::from("seo"));

    // 6) Borrow<str>: String 키를 &str 로 조회합니다.
    let mut scores: HashMap<String, u32> = HashMap::new();
    scores.insert(String::from("kim"), 10);
    scores.insert(String::from("seo"), 20);
    let value = scores.get("kim"); // String: Borrow<str>
    println!("6) HashMap get = {value:?}");

    // 7) Borrow 계약을 확인하는 함수
    fn lookup<Q: ?Sized>(map: &HashMap<String, u32>, key: &Q) -> Option<u32>
    where
        String: Borrow<Q>,
        Q: std::hash::Hash + Eq,
    {
        map.get(key).copied()
    }
    println!("7) lookup = {:?}", lookup(&scores, "seo"));
}
