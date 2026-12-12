// use 경로: crate::, self::, super::, 별칭(as), 중괄호, pub use 재내보내기

mod app {
    pub mod config {
        pub fn load() -> String {
            String::from("config: ok")
        }

        pub fn version() -> &'static str {
            "1.0"
        }
    }

    pub mod db {
        pub fn connect() -> String {
            String::from("db: connected")
        }
    }

    pub mod service {
        // 부모(app)의 형제 모듈을 super 로 찾습니다.
        use super::config;
        use super::db::connect as connect_db;

        pub fn start() -> String {
            format!("{} / {} / {}", config::load(), config::version(), connect_db())
        }
    }
}

// 크레이트 루트 기준 경로
use crate::app::config::{self, load};
use crate::app::db;
use crate::app::service;

// 파사드 모듈: 공개 이름을 한곳에 모읍니다.
mod facade {
    pub use crate::app::config::load as load_config;
    pub use crate::app::db::connect;
}

fn main() {
    // 1) 중괄호로 여러 항목 가져오기
    println!("1) {} ({})", load(), config::version());

    // 2) 별칭으로 이름 충돌 피하기
    let message = db::connect();
    println!("2) {message}");

    // 3) 모듈 경유 호출
    println!("3) {}", service::start());

    // 4) pub use 로 만든 파사드 경로
    println!("4) {} / {}", facade::load_config(), facade::connect());

    // 5) use 는 별칭일 뿐, 원래 경로도 그대로 유효합니다.
    println!("5) {}", crate::app::config::load());

    // 6) self:: 는 현재 모듈을 가리킵니다. 아래처럼 쓰면 명시적입니다.
    let here = self::facade::connect();
    println!("6) self:: 경로 = {here}");

    // 7) 표준 라이브러리도 같은 방식으로 가져옵니다.
    use std::collections::{BTreeMap, HashMap};
    let mut hash = HashMap::new();
    hash.insert("a", 1);
    let mut tree = BTreeMap::new();
    tree.insert("a", 1);
    println!("7) HashMap={:?}, BTreeMap={:?}", hash.get("a"), tree.get("a"));
}
