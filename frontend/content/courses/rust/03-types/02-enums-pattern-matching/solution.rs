// 정답: 지원 티켓 enum 과 패턴 매칭
//
// 아래 enum 과 함수를 완성하세요. 지금 코드는 컴파일은 되지만 분류와 파싱이 틀려서
// 자가 채점에서 실패합니다. 함수 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. Severity::label(&self) -> &'static str
//    Low → "low", Medium → "medium", High → "high", Critical → "critical".
// 2. severity_score(&Ticket) -> u8
//    Bug: Low 1, Medium 2, High 4, Critical 8.
//    Feature: 2.
//    Ops: minutes 가 60 이상이면 4, 15 이상이면 2, 그 미만이면 1.
// 3. summary(&Ticket) -> String
//    Bug → "BUG#<id>(<severity label>)"   예: "BUG#1(critical)"
//    Feature → "FEATURE#<id>(<owner>)"    예: "FEATURE#3(kim)"
//    Ops → "OPS#<id>(<minutes>m)"          예: "OPS#4(45m)"
// 4. parse_ticket(&str) -> Option<Ticket>
//    형식: "bug:<id>:<severity>", "feature:<id>:<owner>", "ops:<id>:<minutes>"
//    - 정확히 세 조각이어야 합니다.
//    - id 는 1 이상의 u32.
//    - 종류와 severity 는 대소문자 구분 없이 low/medium/high/critical.
//    - owner 는 앞뒤 공백을 제거한 뒤 비어 있으면 안 됩니다.
//    - minutes 는 1..=480.
//    - 그 밖의 종류·형식은 None.
// 5. critical_ids(&[Ticket]) -> Vec<u32>
//    Bug 이면서 Severity::Critical 인 티켓의 id 만 입력 순서대로.
// 6. is_critical(&Ticket) -> bool
//    matches! 로 판정하세요.
// 7. owner_or_platform(&Ticket) -> &str
//    Feature 는 owner, 나머지는 "platform".

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Severity {
    Low,
    Medium,
    High,
    Critical,
}

impl Severity {
    fn label(&self) -> &'static str {
        match self {
            Severity::Low => "low",
            Severity::Medium => "medium",
            Severity::High => "high",
            Severity::Critical => "critical",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
enum Ticket {
    Bug { id: u32, severity: Severity },
    Feature { id: u32, owner: String },
    Ops { id: u32, minutes: u32 },
}

fn severity_score(ticket: &Ticket) -> u8 {
    match ticket {
        Ticket::Bug { severity, .. } => match severity {
            Severity::Low => 1,
            Severity::Medium => 2,
            Severity::High => 4,
            Severity::Critical => 8,
        },
        Ticket::Feature { .. } => 2,
        Ticket::Ops { minutes, .. } => {
            if *minutes >= 60 {
                4
            } else if *minutes >= 15 {
                2
            } else {
                1
            }
        }
    }
}

fn summary(ticket: &Ticket) -> String {
    match ticket {
        Ticket::Bug { id, severity } => format!("BUG#{id}({})", severity.label()),
        Ticket::Feature { id, owner } => format!("FEATURE#{id}({owner})"),
        Ticket::Ops { id, minutes } => format!("OPS#{id}({minutes}m)"),
    }
}

fn parse_ticket(raw: &str) -> Option<Ticket> {
    let mut parts = raw.trim().split(':');
    // 정확히 세 조각인지 한 번에 확인합니다. 네 번째 조각이 있으면 None.
    let (Some(kind), Some(id_raw), Some(arg), None) =
        (parts.next(), parts.next(), parts.next(), parts.next())
    else {
        return None;
    };

    let id: u32 = id_raw.parse().ok()?;
    if id == 0 {
        return None;
    }

    match kind.to_ascii_lowercase().as_str() {
        "bug" => {
            let severity = match arg.to_ascii_lowercase().as_str() {
                "low" => Severity::Low,
                "medium" => Severity::Medium,
                "high" => Severity::High,
                "critical" => Severity::Critical,
                _ => return None,
            };
            Some(Ticket::Bug { id, severity })
        }
        "feature" => {
            let owner = arg.trim();
            if owner.is_empty() {
                return None;
            }
            Some(Ticket::Feature { id, owner: owner.to_string() })
        }
        "ops" => {
            let minutes: u32 = arg.parse().ok()?;
            if !(1..=480).contains(&minutes) {
                return None;
            }
            Some(Ticket::Ops { id, minutes })
        }
        _ => None,
    }
}

fn critical_ids(tickets: &[Ticket]) -> Vec<u32> {
    tickets
        .iter()
        .filter_map(|ticket| match ticket {
            Ticket::Bug { id, severity: Severity::Critical } => Some(*id),
            _ => None,
        })
        .collect()
}

fn is_critical(ticket: &Ticket) -> bool {
    matches!(ticket, Ticket::Bug { severity: Severity::Critical, .. })
}

fn owner_or_platform(ticket: &Ticket) -> &str {
    match ticket {
        Ticket::Feature { owner, .. } => owner,
        _ => "platform",
    }
}

fn main() {
    // ---- 자가 채점
    assert_eq!(Severity::Low.label(), "low", "Severity::label: Low");
    assert_eq!(Severity::Medium.label(), "medium", "Severity::label: Medium");
    assert_eq!(Severity::High.label(), "high", "Severity::label: High");
    assert_eq!(Severity::Critical.label(), "critical", "Severity::label: Critical");

    let tickets = vec![
        Ticket::Bug { id: 1, severity: Severity::Critical },
        Ticket::Bug { id: 2, severity: Severity::High },
        Ticket::Feature { id: 3, owner: String::from("kim") },
        Ticket::Ops { id: 4, minutes: 45 },
        Ticket::Ops { id: 5, minutes: 90 },
        Ticket::Bug { id: 6, severity: Severity::Critical },
    ];

    let scores: Vec<u8> = tickets.iter().map(severity_score).collect();
    assert_eq!(scores, vec![8, 4, 2, 2, 4, 8], "severity_score: Bug/Feature/Ops 점수 규칙을 확인하세요");
    assert_eq!(severity_score(&Ticket::Ops { id: 7, minutes: 14 }), 1, "severity_score: Ops 15분 미만은 1");
    assert_eq!(severity_score(&Ticket::Ops { id: 8, minutes: 15 }), 2, "severity_score: Ops 15분 이상은 2");

    assert_eq!(summary(&tickets[0]), "BUG#1(critical)", "summary: Bug 형식이 틀렸습니다");
    assert_eq!(summary(&tickets[1]), "BUG#2(high)", "summary: Bug severity 이름을 쓰세요");
    assert_eq!(summary(&tickets[2]), "FEATURE#3(kim)", "summary: Feature 형식이 틀렸습니다");
    assert_eq!(summary(&tickets[3]), "OPS#4(45m)", "summary: Ops 형식이 틀렸습니다");

    assert_eq!(
        parse_ticket("bug:7:high"),
        Some(Ticket::Bug { id: 7, severity: Severity::High }),
        "parse_ticket: bug 파싱"
    );
    assert_eq!(
        parse_ticket("BUG:8:CrItIcAl"),
        Some(Ticket::Bug { id: 8, severity: Severity::Critical }),
        "parse_ticket: severity 는 대소문자를 구분하지 않습니다"
    );
    assert_eq!(
        parse_ticket("feature:9:seo"),
        Some(Ticket::Feature { id: 9, owner: String::from("seo") }),
        "parse_ticket: feature 파싱"
    );
    assert_eq!(
        parse_ticket("ops:10:120"),
        Some(Ticket::Ops { id: 10, minutes: 120 }),
        "parse_ticket: ops 파싱"
    );
    assert_eq!(
        parse_ticket("feature:11:  park  "),
        Some(Ticket::Feature { id: 11, owner: String::from("park") }),
        "parse_ticket: owner 의 앞뒤 공백을 제거하세요"
    );

    for bad in [
        "",
        "bug:0:high",
        "bug:7:urgent",
        "bug:7",
        "bug:7:high:extra",
        "feature:8:   ",
        "ops:9:0",
        "ops:9:481",
        "ops:9:abc",
        "chore:1:x",
    ] {
        assert!(parse_ticket(bad).is_none(), "parse_ticket: {bad:?} 는 None 이어야 합니다");
    }

    assert_eq!(critical_ids(&tickets), vec![1, 6], "critical_ids: Critical Bug 만 골라야 합니다");
    assert!(critical_ids(&[]).is_empty(), "critical_ids: 빈 입력은 빈 Vec");
    assert!(is_critical(&tickets[0]), "is_critical: Critical Bug 는 true");
    assert!(!is_critical(&tickets[1]), "is_critical: High Bug 는 false");
    assert!(!is_critical(&tickets[3]), "is_critical: Ops 는 false");
    assert_eq!(owner_or_platform(&tickets[2]), "kim", "owner_or_platform: Feature 는 owner");
    assert_eq!(owner_or_platform(&tickets[0]), "platform", "owner_or_platform: 나머지는 platform");

    println!("✅ 모든 테스트 통과!");
}
