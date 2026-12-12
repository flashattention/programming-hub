// 정답: 표준 트레이트로 온도 타입과 드롭 로그 만들기
//
// 아래 구현을 완성하세요. 지금 코드는 컴파일은 되지만 출력·검증이 틀려서
// 자가 채점에서 실패합니다. 타입 정의, 시그니처, 채점 구역은 바꾸지 마세요.
//
// 1. Display for Celsius: "<값>°C"   예) 21 → "21°C", -5 → "-5°C"
// 2. TryFrom<i32> for Celsius: -273 이상만 허용. 미만이면 TempError::TooCold.
// 3. From<Celsius> for i32: 내부 값 추출.
// 4. FromStr for Celsius: 앞뒤 공백과 선택적 C/c 접미사를 허용.
//    "21", " 21c ", "-5C" → Ok. "abc", "21.5", "-274c" → Err.
//    파싱 실패는 TempError::Parse, 범위 실패는 TempError::TooCold.
// 5. TempError 의 Display: Parse 는 "온도 파싱 실패: <원인>",
//    TooCold 는 "절대 영도보다 낮습니다: <값>°C" 를 포함.
// 6. Deref for Celsius: Target = i32.
// 7. Session 의 Drop: 로그에 "drop:<name>" 을 남깁니다.
//    DropLog::snapshot 으로 기록을 확인할 수 있습니다.

use std::cell::RefCell;
use std::fmt;
use std::num::ParseIntError;
use std::ops::Deref;
use std::rc::Rc;
use std::str::FromStr;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Celsius(i32);

impl fmt::Display for Celsius {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}°C", self.0)
    }
}

#[derive(Debug, PartialEq)]
enum TempError {
    Parse(ParseIntError),
    TooCold(i32),
}

impl fmt::Display for TempError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TempError::Parse(error) => write!(f, "온도 파싱 실패: {error}"),
            TempError::TooCold(value) => write!(f, "절대 영도보다 낮습니다: {value}°C"),
        }
    }
}

impl TryFrom<i32> for Celsius {
    type Error = TempError;

    fn try_from(value: i32) -> Result<Self, Self::Error> {
        if value < -273 {
            Err(TempError::TooCold(value))
        } else {
            Ok(Celsius(value))
        }
    }
}

impl From<Celsius> for i32 {
    fn from(value: Celsius) -> Self {
        value.0
    }
}

impl FromStr for Celsius {
    type Err = TempError;

    fn from_str(raw: &str) -> Result<Self, Self::Err> {
        let cleaned = raw
            .trim()
            .trim_end_matches(|c| c == 'C' || c == 'c')
            .trim();
        let value: i32 = cleaned.parse().map_err(TempError::Parse)?;
        Celsius::try_from(value)
    }
}

impl Deref for Celsius {
    type Target = i32;

    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

#[derive(Clone)]
struct DropLog {
    entries: Rc<RefCell<Vec<String>>>,
}

impl DropLog {
    fn new() -> Self {
        Self { entries: Rc::new(RefCell::new(Vec::new())) }
    }

    fn push(&self, value: String) {
        self.entries.borrow_mut().push(value);
    }

    fn snapshot(&self) -> Vec<String> {
        self.entries.borrow().clone()
    }
}

struct Session {
    name: String,
    log: DropLog,
}

impl Session {
    fn new(name: &str, log: DropLog) -> Self {
        Self { name: name.to_string(), log }
    }
}

impl Drop for Session {
    fn drop(&mut self) {
        self.log.push(format!("drop:{}", self.name));
    }
}

fn main() {
    // ---- 자가 채점
    assert_eq!(Celsius(21).to_string(), "21°C", "Display: 21");
    assert_eq!(Celsius(-5).to_string(), "-5°C", "Display: -5");
    assert_eq!(Celsius(0).to_string(), "0°C", "Display: 0");

    let ok = Celsius::try_from(21).unwrap();
    assert_eq!(ok, Celsius(21), "TryFrom: 21");
    assert_eq!(Celsius::try_from(-273).unwrap(), Celsius(-273), "TryFrom: -273 허용");
    let err = Celsius::try_from(-274).unwrap_err();
    assert_eq!(err, TempError::TooCold(-274), "TryFrom: -274 는 TooCold");
    assert!(err.to_string().contains("절대 영도"), "TempError::Display: TooCold 메시지");

    assert_eq!(i32::from(ok), 21, "From<Celsius> for i32");

    assert_eq!("21".parse::<Celsius>().unwrap(), Celsius(21), "FromStr: 21");
    assert_eq!(" 21c ".parse::<Celsius>().unwrap(), Celsius(21), "FromStr: 공백과 c 접미사");
    assert_eq!("-5C".parse::<Celsius>().unwrap(), Celsius(-5), "FromStr: 대문자 C");
    for bad in ["", "abc", "21.5"] {
        let error = bad.parse::<Celsius>().unwrap_err();
        assert!(matches!(error, TempError::Parse(_)), "FromStr: {bad:?} 는 Parse 오류");
        assert!(error.to_string().contains("파싱"), "FromStr: {bad:?} 메시지에 '파싱' 포함");
    }
    assert!(
        matches!("-274c".parse::<Celsius>().unwrap_err(), TempError::TooCold(-274)),
        "FromStr: 범위 오류는 TooCold"
    );

    assert_eq!(*Celsius(21), 21, "Deref: *celsius");
    assert_eq!(Celsius(-5).abs(), 5, "Deref: i32 메서드 해석");
    assert_eq!(Celsius::default(), Celsius(0), "Default: 0°C");

    let mut values = vec![Celsius(21), Celsius(-5), Celsius(0), Celsius(21)];
    values.sort();
    assert_eq!(values, vec![Celsius(-5), Celsius(0), Celsius(21), Celsius(21)], "Ord: 정렬");

    let unique: std::collections::HashSet<Celsius> = values.iter().copied().collect();
    assert_eq!(unique.len(), 3, "Hash + Eq: 중복 제거");

    let log = DropLog::new();
    {
        let _outer = Session::new("outer", log.clone());
        {
            let _inner = Session::new("inner", log.clone());
        }
        assert_eq!(log.snapshot(), vec!["drop:inner"], "Drop: 안쪽 스코프가 먼저");
    }
    assert_eq!(
        log.snapshot(),
        vec!["drop:inner", "drop:outer"],
        "Drop: 바깥 스코프가 나중"
    );

    println!("✅ 모든 테스트 통과!");
}
