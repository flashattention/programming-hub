// 시맨틱 버전(SemVer)과 caret 요구사항을 직접 구현해 봅니다.
//
// Cargo 의 `serde = "1.0"` 은 caret 요구사항으로, `>=1.0.0, <2.0.0` 을 뜻합니다.
// 0.x 버전은 공개 API 가 불안정하다고 보고 범위를 더 좁게 해석합니다.

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Version {
    major: u64,
    minor: u64,
    patch: u64,
}

impl Version {
    fn parse(raw: &str) -> Result<Self, String> {
        let parts: Vec<&str> = raw.trim().split('.').collect();
        if parts.len() != 3 {
            return Err(format!("major.minor.patch 형식이 아닙니다: {raw:?}"));
        }
        let major = parts[0].parse().map_err(|e| format!("major: {e}"))?;
        let minor = parts[1].parse().map_err(|e| format!("minor: {e}"))?;
        let patch = parts[2].parse().map_err(|e| format!("patch: {e}"))?;
        Ok(Self { major, minor, patch })
    }

    fn display(self) -> String {
        format!("{}.{}.{}", self.major, self.minor, self.patch)
    }
}

fn caret_matches(current: Version, required: Version) -> bool {
    if current < required {
        return false;
    }
    if required.major > 0 {
        current.major == required.major
    } else if required.minor > 0 {
        current.major == 0 && current.minor == required.minor
    } else {
        current.major == 0 && current.minor == 0 && current.patch == required.patch
    }
}

fn main() {
    let required = Version::parse("1.2.3").expect("버전");
    assert!(caret_matches(Version::parse("1.2.3").unwrap(), required));
    assert!(caret_matches(Version::parse("1.9.0").unwrap(), required));
    assert!(!caret_matches(Version::parse("2.0.0").unwrap(), required));
    assert!(!caret_matches(Version::parse("1.2.2").unwrap(), required));

    // 0.x 는 minor 가 호환성 경계입니다.
    let zero_minor = Version::parse("0.2.3").unwrap();
    assert!(caret_matches(Version::parse("0.2.9").unwrap(), zero_minor));
    assert!(!caret_matches(Version::parse("0.3.0").unwrap(), zero_minor));

    // 0.0.x 는 patch 단위로만 호환됩니다.
    let zero_patch = Version::parse("0.0.3").unwrap();
    assert!(caret_matches(Version::parse("0.0.3").unwrap(), zero_patch));
    assert!(!caret_matches(Version::parse("0.0.4").unwrap(), zero_patch));

    assert!(Version::parse("1.2").is_err());
    assert!(Version::parse("a.b.c").is_err());

    println!("요구: ^{}", required.display());
    println!("✅ SemVer caret 호환성 확인 완료");
}
