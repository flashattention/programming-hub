// 정적 디스패치 vs 동적 디스패치: 코드 크기와 호출 방식의 trade-off
// vtable 을 통한 간접 호출과 제네릭 단형화를 크기·타입 이름으로 비교합니다.

trait Encoder {
    fn encode(&self, value: &str) -> String;
    fn name(&self) -> &str;
}

struct Plain;
struct Hex;
struct Bracketed;

impl Encoder for Plain {
    fn encode(&self, value: &str) -> String {
        value.to_string()
    }
    fn name(&self) -> &str {
        "plain"
    }
}

impl Encoder for Hex {
    fn encode(&self, value: &str) -> String {
        value.bytes().map(|b| format!("{b:02x}")).collect()
    }
    fn name(&self) -> &str {
        "hex"
    }
}

impl Encoder for Bracketed {
    fn encode(&self, value: &str) -> String {
        format!("[{value}]")
    }
    fn name(&self) -> &str {
        "bracketed"
    }
}

// 정적: E 마다 별도 함수가 생성됩니다.
fn encode_static<E: Encoder>(encoder: &E, value: &str) -> String {
    encoder.encode(value)
}

// 동적: 함수는 한 벌, 호출은 vtable 을 통해.
fn encode_dynamic(encoder: &dyn Encoder, value: &str) -> String {
    encoder.encode(value)
}

fn main() {
    // 1) 같은 결과, 다른 디스패치
    let hex = Hex;
    let plain = Plain;
    println!("1) static hex = {}", encode_static(&hex, "AB"));
    println!("   dynamic hex = {}", encode_dynamic(&hex, "AB"));

    // 2) dyn 은 이종 컬렉션을 허용합니다.
    let encoders: Vec<Box<dyn Encoder>> = vec![
        Box::new(Plain),
        Box::new(Hex),
        Box::new(Bracketed),
    ];
    println!("2) pipeline:");
    for encoder in &encoders {
        println!("  {} → {}", encoder.name(), encode_dynamic(encoder.as_ref(), "AB"));
    }

    // 3) 크기 비교
    println!(
        "3) &dyn Encoder={}B, Box<dyn Encoder>={}B, &Hex={}B",
        std::mem::size_of::<&dyn Encoder>(),
        std::mem::size_of::<Box<dyn Encoder>>(),
        std::mem::size_of::<&Hex>()
    );

    // 4) 정적 디스패치는 구체 타입이 타입 이름에 남습니다.
    println!(
        "4) encode_static::<Hex> = {}",
        std::any::type_name::<fn(&Hex, &str) -> String>()
    );
    println!(
        "   encode_dynamic = {}",
        std::any::type_name::<fn(&dyn Encoder, &str) -> String>()
    );

    // 5) 반복 호출해도 결과는 같습니다. 실제 성능은 벤치마크로 측정하세요.
    let values = ["A", "BC", "DEF"];
    let total: usize = values
        .iter()
        .map(|value| encode_dynamic(&hex, value).len())
        .sum();
    println!("5) 인코딩 길이 합 = {total}");

    // 6) Box<dyn> 는 소유권을 가지므로 함수에서 돌려줄 수 있습니다.
    fn pick(hex: bool) -> Box<dyn Encoder> {
        if hex {
            Box::new(Hex)
        } else {
            Box::new(Bracketed)
        }
    }
    println!("6) pick(true) = {}", pick(true).encode("A"));
    println!("   pick(false) = {}", pick(false).encode("A"));
}
