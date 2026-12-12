// dyn Trait: 서로 다른 타입을 하나의 컬렉션에 담기
// Box<dyn Trait> 와 &dyn Trait, vtable 기반 동적 호출을 확인합니다.

trait Notifier {
    fn send(&self, message: &str) -> String;
    fn name(&self) -> &str;
}

struct EmailNotifier {
    address: String,
}

struct SmsNotifier {
    phone: String,
}

struct SlackNotifier {
    channel: String,
}

impl Notifier for EmailNotifier {
    fn send(&self, message: &str) -> String {
        format!("mailto:{} — {message}", self.address)
    }

    fn name(&self) -> &str {
        "email"
    }
}

impl Notifier for SmsNotifier {
    fn send(&self, message: &str) -> String {
        format!("sms:{} — {message}", self.phone)
    }

    fn name(&self) -> &str {
        "sms"
    }
}

impl Notifier for SlackNotifier {
    fn send(&self, message: &str) -> String {
        format!("#{} — {message}", self.channel)
    }

    fn name(&self) -> &str {
        "slack"
    }
}

// 빌린 트레이트 객체의 슬라이스
fn notify_all(notifiers: &[&dyn Notifier], message: &str) {
    for notifier in notifiers {
        println!("  {}: {}", notifier.name(), notifier.send(message));
    }
}

fn build(kind: &str) -> Box<dyn Notifier> {
    match kind {
        "email" => Box::new(EmailNotifier { address: String::from("kim@example.com") }),
        "slack" => Box::new(SlackNotifier { channel: String::from("ops") }),
        _ => Box::new(SmsNotifier { phone: String::from("010-0000-0000") }),
    }
}

fn main() {
    // 1) 이종 타입을 한 Vec 에 담습니다.
    let notifiers: Vec<Box<dyn Notifier>> = vec![
        Box::new(EmailNotifier { address: String::from("kim@example.com") }),
        Box::new(SmsNotifier { phone: String::from("010-1234-5678") }),
        Box::new(SlackNotifier { channel: String::from("payments") }),
    ];

    println!("1) 전체 알림:");
    for notifier in &notifiers {
        println!("  {}: {}", notifier.name(), notifier.send("배포 완료"));
    }

    // 2) Box<dyn> → &dyn 로 빌려 전달
    let borrowed: Vec<&dyn Notifier> = notifiers.iter().map(|boxed| boxed.as_ref()).collect();
    println!("2) 빌린 객체:");
    notify_all(&borrowed, "점검 시작");

    // 3) 런타임 선택
    println!("3) 런타임 선택:");
    for kind in ["email", "sms", "slack"] {
        let notifier = build(kind);
        println!("  {} → {}", notifier.name(), notifier.send("선택됨"));
    }

    // 4) fat pointer 크기
    println!(
        "4) &dyn={}B, Box<dyn>={}B, &EmailNotifier={}B",
        std::mem::size_of::<&dyn Notifier>(),
        std::mem::size_of::<Box<dyn Notifier>>(),
        std::mem::size_of::<&EmailNotifier>()
    );

    // 5) dyn 은 구체 타입을 지웁니다. 디버깅에는 type_name_of_val 이 유용합니다.
    let dynamic: &dyn Notifier = notifiers[0].as_ref();
    println!(
        "5) 실제 타입: {} / 이름: {}",
        std::any::type_name_of_val(&dynamic),
        dynamic.name()
    );
}
