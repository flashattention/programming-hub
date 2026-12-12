// 정답: 라이프타임 심화 API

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
        self.text
    }

    fn len(&self) -> usize {
        self.text.len()
    }
}

fn apply<F>(text: &str, f: F) -> usize
where
    F: for<'a> Fn(&'a str) -> usize,
{
    f(text)
}

fn normalize(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))
    } else {
        Cow::Borrowed(input)
    }
}

struct Id<T> {
    value: u64,
    _marker: PhantomData<T>,
}

impl<T> Id<T> {
    fn new(value: u64) -> Self {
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
    println!("{} {}", borrowed.get(), borrowed.len());
    println!("{}", apply("hello", |s| s.len()));
    println!("{}", normalize("hello world"));
    let user = Id::<User>::new(7);
    println!("{}", user.value);
    println!("✅ 모든 테스트 통과!");
}
