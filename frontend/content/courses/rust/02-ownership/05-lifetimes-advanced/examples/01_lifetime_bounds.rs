// 예제 1: 라이프타임 바운드와 트레이트 객체

trait Describe {
    fn describe(&self) -> String;
}

struct Borrowed<'a> {
    text: &'a str,
}

impl Describe for Borrowed<'_> {
    fn describe(&self) -> String {
        format!("빌린 텍스트: {}", self.text)
    }
}

struct Wrapper<'a, T: 'a> {
    value: &'a T,
}

impl<'a, T: 'a> Wrapper<'a, T> {
    fn new(value: &'a T) -> Self {
        Self { value }
    }

    fn get(&self) -> &'a T {
        self.value
    }
}

fn make<'a>(text: &'a str) -> Box<dyn Describe + 'a> {
    Box::new(Borrowed { text })
}

fn main() {
    let number = 42;
    let wrapper = Wrapper::new(&number);
    println!("wrapper: {}", wrapper.get());

    let text = String::from("hello");
    let described = make(&text);
    println!("{}", described.describe());

    let items = vec![String::from("a"), String::from("b")];
    let views: Vec<Box<dyn Describe + '_>> = items
        .iter()
        .map(|item| Box::new(Borrowed { text: item }) as Box<dyn Describe + '_>)
        .collect();
    for view in &views {
        println!("{}", view.describe());
    }
}
