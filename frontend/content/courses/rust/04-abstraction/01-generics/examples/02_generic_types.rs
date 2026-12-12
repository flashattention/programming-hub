// 제네릭 구조체·열거형·impl: Pair, Stack, Either, const 제네릭 Buffer
// 특정 타입 전용 impl 블록과 const 제네릭의 크기를 확인합니다.

#[derive(Debug, PartialEq)]
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fn new(first: A, second: B) -> Self {
        Self { first, second }
    }

    fn swap(self) -> Pair<B, A> {
        Pair { first: self.second, second: self.first }
    }

    fn into_tuple(self) -> (A, B) {
        (self.first, self.second)
    }
}

// 특정 타입 조합에만 있는 메서드
impl Pair<i32, i32> {
    fn sum(&self) -> i32 {
        self.first + self.second
    }
}

#[derive(Debug, PartialEq)]
struct Stack<T> {
    items: Vec<T>,
}

impl<T> Stack<T> {
    fn new() -> Self {
        Self { items: Vec::new() }
    }

    fn push(&mut self, value: T) {
        self.items.push(value);
    }

    fn pop(&mut self) -> Option<T> {
        self.items.pop()
    }

    fn peek(&self) -> Option<&T> {
        self.items.last()
    }

    fn len(&self) -> usize {
        self.items.len()
    }

    fn is_empty(&self) -> bool {
        self.items.is_empty()
    }
}

impl Stack<i32> {
    fn sum(&self) -> i32 {
        self.items.iter().sum()
    }
}

#[derive(Debug, PartialEq)]
enum Either<L, R> {
    Left(L),
    Right(R),
}

impl<L, R> Either<L, R> {
    fn is_left(&self) -> bool {
        matches!(self, Either::Left(_))
    }
}

// const 제네릭: 길이가 타입의 일부입니다.
#[derive(Debug)]
struct Buffer<const N: usize> {
    data: [u8; N],
}

impl<const N: usize> Buffer<N> {
    fn new() -> Self {
        Self { data: [0; N] }
    }

    fn len(&self) -> usize {
        N
    }

    fn fill(mut self, value: u8) -> Self {
        self.data = [value; N];
        self
    }
}

fn main() {
    // 1) Pair
    let pair = Pair::new(1, "one");
    println!("1) {:?}", pair);
    println!("   swap: {:?}", pair.swap());

    let numeric = Pair::new(10, 20);
    println!("2) Pair<i32,i32>::sum = {}", numeric.sum());
    println!("   into_tuple = {:?}", Pair::new("a", 1).into_tuple());

    // 2) Stack<T>
    let mut stack = Stack::new();
    stack.push(1);
    stack.push(2);
    stack.push(3);
    println!("3) len={}, peek={:?}, sum={}", stack.len(), stack.peek(), stack.sum());
    println!("   pop={:?}, pop={:?}, 남은 len={}", stack.pop(), stack.pop(), stack.len());
    println!("   empty={}", stack.is_empty());

    let mut words: Stack<String> = Stack::new();
    words.push(String::from("a"));
    println!("4) Stack<String> peek={:?}", words.peek());

    // 3) Either
    let left: Either<i32, &str> = Either::Left(1);
    let right: Either<i32, &str> = Either::Right("error");
    println!("5) left.is_left={}, right.is_left={}", left.is_left(), right.is_left());
    for value in [left, right] {
        match value {
            Either::Left(number) => println!("   Left({number})"),
            Either::Right(text) => println!("   Right({text})"),
        }
    }

    // 4) const 제네릭
    let small: Buffer<16> = Buffer::new();
    let large = Buffer::<1024>::new().fill(7);
    println!("6) small.len={}, large.len={}, large[0]={}", small.len(), large.len(), large.data[0]);
    println!(
        "   Buffer<16>={}B, Buffer<1024>={}B",
        std::mem::size_of::<Buffer<16>>(),
        std::mem::size_of::<Buffer<1024>>()
    );
}
