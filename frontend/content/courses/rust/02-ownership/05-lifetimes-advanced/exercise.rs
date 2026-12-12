// 과제: 라이프타임 심화 API를 완성하세요.
//
// 1) Borrowed<'a>
//    - new(text: &'a str) -> Self
//    - get(&self) -> &'a str
//    - len(&self) -> usize
// 2) apply<F>(text, f) -> usize
//    - F: for<'a> Fn(&'a str) -> usize
// 3) normalize(input: &str) -> Cow<'_, str>
//    - 공백이 있으면 공백을 "_"로 바꾼 Owned
//    - 없으면 Borrowed
// 4) Id<T> (PhantomData)
//    - new(value) -> Self, value 필드 public
//
// 실행: rustc --edition 2024 exercise.rs && ./exercise
// 정답: solution.rs

use std::borrow::Cow;
use std::marker::PhantomData;

struct Borrowed<'a> {
    text: &'a str,
}

impl<'a> Borrowed<'a> {
    fn new(text: &'a str) -> Self {
        Self { text }
    }

    fn get(&self) -> &'a str {
        // TODO: 원본 참조를 그대로 반환
        ""
    }

    fn len(&self) -> usize {
        // TODO
        0
    }
}

fn apply<F>(text: &str, f: F) -> usize
where
    F: for<'a> Fn(&'a str) -> usize,
{
    // TODO
    let _ = f;
    let _ = text;
    0
}

fn normalize(input: &str) -> Cow<'_, str> {
    // TODO
    Cow::Borrowed(input)
}

struct Id<T> {
    value: u64,
    _marker: PhantomData<T>,
}

impl<T> Id<T> {
    fn new(value: u64) -> Self {
        // TODO
        Self {
            value,
            _marker: PhantomData,
        }
    }
}

struct User;

fn main() {
    let text = String::from("hello world");
    let borrowed = Borrowed::new(&text);
    assert_eq!(borrowed.get(), "hello world");
    assert_eq!(borrowed.len(), 11);
    assert_eq!(borrowed.get().as_ptr(), text.as_ptr());

    assert_eq!(apply("hello", |s| s.len()), 5);
    assert_eq!(apply("한빛", |s| s.chars().count()), 2);

    let unchanged = normalize("hello");
    assert!(matches!(unchanged, Cow::Borrowed(_)));
    let changed = normalize("hello world");
    assert!(matches!(changed, Cow::Owned(_)));
    assert_eq!(changed, "hello_world");

    let user = Id::<User>::new(7);
    assert_eq!(user.value, 7);
    assert_eq!(std::mem::size_of::<Id<User>>(), 8);

    println!("✅ 모든 테스트 통과!");
}
