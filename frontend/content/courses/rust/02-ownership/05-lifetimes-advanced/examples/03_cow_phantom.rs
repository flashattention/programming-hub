// 예제 3: Cow·AsRef·PhantomData

use std::borrow::Cow;
use std::marker::PhantomData;
use std::path::Path;

fn normalize(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))
    } else {
        Cow::Borrowed(input)
    }
}

fn read_len(path: impl AsRef<Path>) -> usize {
    path.as_ref().to_string_lossy().len()
}

struct Id<T> {
    value: u64,
    _marker: PhantomData<T>,
}

struct User;
struct Order;

impl<T> Id<T> {
    fn new(value: u64) -> Self {
        Self {
            value,
            _marker: PhantomData,
        }
    }
}

fn main() {
    let borrowed = normalize("hello");
    let owned = normalize("hello world");
    println!("borrowed is borrowed: {}", matches!(borrowed, Cow::Borrowed(_)));
    println!("owned: {owned}");

    println!("path len: {}", read_len("data/orders.json"));
    println!("str len: {}", read_len("data"));

    let user = Id::<User>::new(1);
    let order = Id::<Order>::new(2);
    println!("user={} order={}", user.value, order.value);
    println!("Id size: {}", std::mem::size_of::<Id<User>>());
}
