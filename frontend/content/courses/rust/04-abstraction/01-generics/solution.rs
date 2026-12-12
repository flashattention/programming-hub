// 정답: 제네릭 Stack, Range, 유틸리티 함수
//
// 아래 제네릭 타입과 함수를 완성하세요. 지금 코드는 컴파일은 되지만 동작이 비어 있어서
// 자가 채점에서 실패합니다. 타입 매개변수, 바운드, 시그니처, 채점 구역은 바꾸지 마세요.
//
// 1. Stack<T>
//    new, push, pop, peek, len, is_empty.
//    pop 은 마지막 값을 꺼내고, peek 은 마지막 값의 참조를 돌려줍니다.
// 2. impl Stack<i32> { fn sum(&self) -> i32 }
//    모든 원소의 합. 빈 스택은 0.
// 3. Range<T: PartialOrd>
//    new(start, end), contains(&value), overlap(&other).
//    contains 는 start <= value <= end.
//    overlap 은 두 구간이 하나라도 겹치면 true (끝점 포함).
// 4. largest<T: PartialOrd + Copy>(values) -> Option<T>
//    최댓값. 빈 슬라이스는 None.
// 5. min_max<T: PartialOrd + Copy>(values) -> Option<(T, T)>
//    (최솟값, 최댓값). 빈 슬라이스는 None. 하나면 같은 값 두 번.
// 6. repeat<T: Clone>(value, n) -> Vec<T>
//    value 의 사본 n 개.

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
struct Range<T> {
    start: T,
    end: T,
}

impl<T: PartialOrd> Range<T> {
    fn new(start: T, end: T) -> Self {
        Self { start, end }
    }

    fn contains(&self, value: &T) -> bool {
        &self.start <= value && value <= &self.end
    }

    fn overlap(&self, other: &Range<T>) -> bool {
        &self.start <= &other.end && &other.start <= &self.end
    }
}

fn largest<T: PartialOrd + Copy>(values: &[T]) -> Option<T> {
    let mut best = *values.first()?;
    for value in &values[1..] {
        if *value > best {
            best = *value;
        }
    }
    Some(best)
}

fn min_max<T: PartialOrd + Copy>(values: &[T]) -> Option<(T, T)> {
    let first = *values.first()?;
    let (mut min, mut max) = (first, first);
    for &value in &values[1..] {
        if value < min {
            min = value;
        }
        if value > max {
            max = value;
        }
    }
    Some((min, max))
}

fn repeat<T: Clone>(value: &T, n: usize) -> Vec<T> {
    vec![value.clone(); n]
}

fn main() {
    // ---- 자가 채점
    let mut stack: Stack<i32> = Stack::new();
    assert!(stack.is_empty(), "Stack::is_empty: 새 스택은 비어 있어야 합니다");
    assert_eq!(stack.len(), 0, "Stack::len: 새 스택의 길이는 0");
    assert_eq!(stack.pop(), None, "Stack::pop: 빈 스택은 None");
    assert_eq!(stack.peek(), None, "Stack::peek: 빈 스택은 None");

    stack.push(1);
    stack.push(2);
    stack.push(3);
    assert_eq!(stack.len(), 3, "Stack::push: 세 번 push 후 길이 3");
    assert!(!stack.is_empty(), "Stack::is_empty: 원소가 있으면 false");
    assert_eq!(stack.peek(), Some(&3), "Stack::peek: 마지막 값의 참조");
    assert_eq!(stack.pop(), Some(3), "Stack::pop: LIFO 로 마지막 값");
    assert_eq!(stack.pop(), Some(2), "Stack::pop: 그다음 값");
    assert_eq!(stack.len(), 1, "Stack::pop: 길이가 줄어야 합니다");

    let mut words: Stack<String> = Stack::new();
    words.push(String::from("a"));
    words.push(String::from("b"));
    assert_eq!(words.peek().map(String::as_str), Some("b"), "Stack<String>::peek");
    assert_eq!(words.pop(), Some(String::from("b")), "Stack<String>::pop");

    let mut numbers: Stack<i32> = Stack::new();
    numbers.push(10);
    numbers.push(20);
    numbers.push(30);
    assert_eq!(numbers.sum(), 60, "Stack<i32>::sum: 10 + 20 + 30");
    assert_eq!(Stack::<i32>::new().sum(), 0, "Stack<i32>::sum: 빈 스택은 0");

    let range = Range::new(1, 5);
    assert!(range.contains(&1), "Range::contains: 시작점 포함");
    assert!(range.contains(&5), "Range::contains: 끝점 포함");
    assert!(range.contains(&3), "Range::contains: 중간");
    assert!(!range.contains(&0), "Range::contains: 왼쪽 밖");
    assert!(!range.contains(&6), "Range::contains: 오른쪽 밖");
    assert!(range.overlap(&Range::new(4, 8)), "Range::overlap: 4~8 과 겹침");
    assert!(range.overlap(&Range::new(5, 5)), "Range::overlap: 끝점만 겹쳐도 true");
    assert!(!range.overlap(&Range::new(6, 10)), "Range::overlap: 6~10 과 안 겹침");
    assert!(!range.overlap(&Range::new(-5, 0)), "Range::overlap: 왼쪽으로 안 겹침");

    let words_range = Range::new(String::from("b"), String::from("d"));
    assert!(words_range.contains(&String::from("c")), "Range<String>::contains");
    assert!(!words_range.contains(&String::from("e")), "Range<String>::contains: 범위 밖");

    assert_eq!(largest(&[3, 9, 2]), Some(9), "largest: i32");
    assert_eq!(largest(&[1.5, 2.5, 0.5]), Some(2.5), "largest: f64");
    assert_eq!(largest(&["apple", "cherry", "banana"]), Some("cherry"), "largest: &str");
    assert_eq!(largest::<i32>(&[]), None, "largest: 빈 슬라이스는 None");

    assert_eq!(min_max(&[3, 1, 9, 4]), Some((1, 9)), "min_max: 최솟값·최댓값");
    assert_eq!(min_max(&[5]), Some((5, 5)), "min_max: 하나면 같은 값 두 번");
    assert_eq!(min_max::<i32>(&[]), None, "min_max: 빈 슬라이스는 None");
    assert_eq!(min_max(&["b", "a", "c"]), Some(("a", "c")), "min_max: &str");

    assert_eq!(repeat(&"ab", 3), vec!["ab", "ab", "ab"], "repeat: 세 개");
    assert_eq!(repeat(&0u8, 0), Vec::<u8>::new(), "repeat: 0개면 빈 Vec");
    assert_eq!(repeat(&String::from("x"), 2), vec![String::from("x"), String::from("x")], "repeat: String");

    println!("✅ 모든 테스트 통과!");
}
