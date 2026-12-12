// Python(PyO3)·Node(napi) 바인딩의 변환 계층을 표준 라이브러리로 모델링합니다.
// 경계를 넘을 때는 소유권이 있는 값으로 변환하고, 타입 오류는 명시적으로 돌려줍니다.

use std::collections::BTreeMap;
use std::fmt;

// 호스트 언어의 값을 흉내 낸 중간 표현입니다. 실제 PyO3 에서는 PyObject,
// napi-rs 에서는 JsUnknown 등이 이 역할을 합니다.
#[derive(Debug, Clone, PartialEq)]
enum Value {
    Int(i64),
    Text(String),
    List(Vec<Value>),
    Map(BTreeMap<String, Value>),
}

#[derive(Debug, PartialEq)]
struct ConvertError(String);

impl fmt::Display for ConvertError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

impl std::error::Error for ConvertError {}

trait IntoValue {
    fn into_value(self) -> Value;
}

trait FromValue: Sized {
    fn from_value(value: &Value) -> Result<Self, ConvertError>;
}

#[derive(Debug, PartialEq)]
struct Order {
    id: u64,
    customer: String,
    total_cents: i64,
}

impl IntoValue for Order {
    fn into_value(self) -> Value {
        let mut map = BTreeMap::new();
        map.insert("id".to_string(), Value::Int(self.id as i64));
        map.insert("customer".to_string(), Value::Text(self.customer));
        map.insert("total_cents".to_string(), Value::Int(self.total_cents));
        Value::Map(map)
    }
}

impl FromValue for Order {
    fn from_value(value: &Value) -> Result<Self, ConvertError> {
        let Value::Map(map) = value else {
            return Err(ConvertError("주문은 객체여야 합니다".into()));
        };

        // 경계에서는 항상 검증합니다. 호스트 언어의 타입은 믿을 수 없습니다.
        let id = match map.get("id") {
            Some(Value::Int(value)) if *value >= 0 => *value as u64,
            Some(Value::Int(_)) => return Err(ConvertError("id 는 0 이상이어야 합니다".into())),
            Some(_) => return Err(ConvertError("id 는 정수여야 합니다".into())),
            None => return Err(ConvertError("id 가 없습니다".into())),
        };

        let customer = match map.get("customer") {
            Some(Value::Text(text)) if !text.is_empty() => text.clone(),
            Some(Value::Text(_)) => return Err(ConvertError("customer 가 비었습니다".into())),
            Some(_) => return Err(ConvertError("customer 는 문자열이어야 합니다".into())),
            None => return Err(ConvertError("customer 가 없습니다".into())),
        };

        let total_cents = match map.get("total_cents") {
            Some(Value::Int(value)) if *value >= 0 => *value,
            Some(Value::Int(_)) => {
                return Err(ConvertError("total_cents 는 0 이상이어야 합니다".into()));
            }
            Some(_) => return Err(ConvertError("total_cents 는 정수여야 합니다".into())),
            None => return Err(ConvertError("total_cents 가 없습니다".into())),
        };

        Ok(Order {
            id,
            customer,
            total_cents,
        })
    }
}

fn render(value: &Value) -> String {
    match value {
        Value::Int(number) => number.to_string(),
        Value::Text(text) => format!("\"{text}\""),
        Value::List(items) => {
            let inner: Vec<String> = items.iter().map(render).collect();
            format!("[{}]", inner.join(","))
        }
        Value::Map(map) => {
            let inner: Vec<String> = map
                .iter()
                .map(|(key, value)| format!("\"{key}\":{}", render(value)))
                .collect();
            format!("{{{}}}", inner.join(","))
        }
    }
}

fn main() {
    let order = Order {
        id: 1001,
        customer: String::from("김하늘"),
        total_cents: 1_290_000,
    };

    // 1) Rust 값 → 호스트 값. 이후 Rust 쪽 소유권과 분리됩니다.
    let value = order.into_value();
    println!("1) 경계를 넘은 값: {}", render(&value));

    // 2) 호스트 값 → Rust 값. 실패할 수 있으므로 Result 입니다.
    let restored = Order::from_value(&value).expect("유효한 주문");
    println!("2) 되돌린 주문: {restored:?}");

    // 3) 타입 오류는 패닉이 아니라 에러로 돌려줍니다.
    let mut broken = BTreeMap::new();
    broken.insert("id".to_string(), Value::Text("1001".into()));
    let error = Order::from_value(&Value::Map(broken)).unwrap_err();
    println!("3) 타입 오류: {error}");

    // 4) 필드 누락도 같은 방식으로 처리합니다.
    let mut missing = BTreeMap::new();
    missing.insert("id".to_string(), Value::Int(1));
    let error = Order::from_value(&Value::Map(missing)).unwrap_err();
    println!("4) 누락 오류: {error}");

    // 5) 리스트 변환: Vec<Order> 를 넘길 때도 각 항목을 변환합니다.
    let values: Vec<Value> = vec![
        Order {
            id: 1,
            customer: "A".into(),
            total_cents: 100,
        }
        .into_value(),
        Order {
            id: 2,
            customer: "B".into(),
            total_cents: 200,
        }
        .into_value(),
    ];
    let parsed: Vec<Order> = values
        .iter()
        .map(Order::from_value)
        .collect::<Result<_, _>>()
        .expect("모두 유효");
    println!("5) 리스트 변환: {}건", parsed.len());
}
