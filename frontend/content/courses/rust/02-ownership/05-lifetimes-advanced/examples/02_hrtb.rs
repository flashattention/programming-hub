// 예제 2: HRTB(for<'a>) 콜백

fn apply<F>(text: &str, f: F) -> usize
where
    F: for<'a> Fn(&'a str) -> usize,
{
    f(text)
}

fn count_matches<F>(texts: &[&str], predicate: F) -> usize
where
    F: for<'a> Fn(&'a str) -> bool,
{
    texts.iter().filter(|text| predicate(text)).count()
}

fn first_word(text: &str) -> &str {
    text.split_whitespace().next().unwrap_or("")
}

fn main() {
    let length = apply("hello", |s| s.len());
    println!("length: {length}");

    let starts = count_matches(&["apple", "apricot", "banana"], |s| s.starts_with('a'));
    println!("starts with a: {starts}");

    let text = String::from("hello world");
    let word = first_word(&text);
    println!("first word: {word}");

    let by_len = apply(&text, |s| s.chars().count());
    println!("chars: {by_len}");
}
