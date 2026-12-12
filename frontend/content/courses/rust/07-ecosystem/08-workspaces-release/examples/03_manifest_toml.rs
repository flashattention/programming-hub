// 워크스페이스 Cargo.toml 을 toml 크레이트로 읽어 설정을 검사합니다.
//
// 실제 빌드에서는 cargo 가 이 파일을 해석합니다. 여기서는 릴리스 전에
// 버전·멤버·프로파일·feature 설정이 기대와 맞는지 확인하는 스크립트를 흉내 냅니다.

fn main() {
    let manifest = r#"
[workspace]
members = ["crates/core", "crates/api", "crates/macros"]
resolver = "2"

[workspace.package]
version = "0.4.0"
edition = "2024"
license = "MIT OR Apache-2.0"

[workspace.dependencies]
serde = { version = "1", features = ["derive"] }
tokio = { version = "1", features = ["full"] }

[profile.release]
lto = "thin"
codegen-units = 1
strip = "symbols"

[profile.release.package."*"]
opt-level = 3
"#;

    let doc: toml::Value = toml::from_str(manifest).expect("TOML 파싱");

    let members: Vec<&str> = doc["workspace"]["members"]
        .as_array()
        .expect("members 배열")
        .iter()
        .map(|value| value.as_str().expect("문자열"))
        .collect();
    assert_eq!(members, vec!["crates/core", "crates/api", "crates/macros"]);

    let version = doc["workspace"]["package"]["version"].as_str().unwrap();
    assert_eq!(version, "0.4.0");
    assert_eq!(doc["workspace"]["package"]["edition"].as_str(), Some("2024"));

    let release = &doc["profile"]["release"];
    assert_eq!(release["lto"].as_str(), Some("thin"));
    assert_eq!(release["codegen-units"].as_integer(), Some(1));
    assert_eq!(release["strip"].as_str(), Some("symbols"));

    let serde_features: Vec<&str> = doc["workspace"]["dependencies"]["serde"]["features"]
        .as_array()
        .unwrap()
        .iter()
        .map(|value| value.as_str().unwrap())
        .collect();
    assert_eq!(serde_features, vec!["derive"]);

    // 멤버 매니페스트의 feature 정의를 해석합니다.
    let api = r#"
[package]
name = "api"
version.workspace = true
edition.workspace = true

[features]
default = ["http"]
http = ["dep:axum", "metrics"]
metrics = []

[dependencies]
axum = { workspace = true, optional = true }
"#;
    let api_doc: toml::Value = toml::from_str(api).expect("멤버 TOML");
    let default_features: Vec<&str> = api_doc["features"]["default"]
        .as_array()
        .unwrap()
        .iter()
        .map(|value| value.as_str().unwrap())
        .collect();
    assert_eq!(default_features, vec!["http"]);
    assert_eq!(
        api_doc["features"]["http"].as_array().unwrap().len(),
        2,
        "http 는 axum 과 metrics 를 켭니다"
    );

    println!("멤버: {members:?}");
    println!("워크스페이스 버전: {version}");
    println!("✅ Cargo.toml 워크스페이스 설정 확인 완료");
}
