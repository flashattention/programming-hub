// 뉴타입 + 봉인 트레이트 + 연관 상수
// 단위가 섞이는 실수를 타입으로 막고, 외부 구현을 막는 sealed trait 패턴을 확인합니다.

mod length {
    use std::fmt;
    use std::ops::Add;

    // 봉인(sealed) 트레이트: 외부 크레이트는 Sealed 를 구현할 수 없으므로
    // Length 의 구현 대상도 이 모듈 안의 타입으로 제한됩니다.
    mod sealed {
        pub trait Sealed {}
    }

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct Meters(pub f64);

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct Feet(pub f64);

    pub trait Length: sealed::Sealed + Copy {
        const UNIT: &'static str;

        fn meters(self) -> f64;

        fn describe(self) -> String {
            format!("{:.2} {}", self.meters(), Self::UNIT)
        }
    }

    impl sealed::Sealed for Meters {}
    impl sealed::Sealed for Feet {}

    impl Length for Meters {
        const UNIT: &'static str = "m";

        fn meters(self) -> f64 {
            self.0
        }
    }

    impl Length for Feet {
        const UNIT: &'static str = "ft";

        fn meters(self) -> f64 {
            self.0 * 0.3048
        }
    }

    impl Add for Meters {
        type Output = Meters;

        fn add(self, rhs: Meters) -> Meters {
            Meters(self.0 + rhs.0)
        }
    }

    impl fmt::Display for Meters {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{:.2}m", self.0)
        }
    }
}

use length::{Feet, Length, Meters};

// 단위가 다른 값은 같은 함수에 들어갈 수 없습니다.
fn total_meters(items: &[Meters]) -> Meters {
    items.iter().copied().fold(Meters(0.0), |acc, m| acc + m)
}

fn main() {
    let room = Meters(4.2);
    let corridor = Meters(2.8);
    println!("1) 합계: {}", total_meters(&[room, corridor]));

    // 2) 연관 상수는 타입마다 다른 값을 제공합니다.
    println!("2) {} / {}", room.describe(), Feet(10.0).describe());

    // 3) 뉴타입은 같은 f64 라도 서로 다른 타입입니다.
    //    아래 줄의 주석을 풀면 컴파일 오류가 납니다.
    // let wrong: Meters = Feet(3.0);
    println!("3) Feet(10.0) = {:.3}m", Feet(10.0).meters());

    // 4) 새 단위가 필요하면 이 모듈 안에서만 구현을 추가합니다.
    //    외부 크레이트에서 impl Length for MyUnit 을 시도하면 Sealed 누락으로 막힙니다.
    let shelf = Meters(1.2);
    println!("4) 선반 높이: {shelf}");
}
