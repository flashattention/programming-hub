// 트레이트 정의·구현·기본 메서드·제네릭 바운드
// 같은 계약을 만족하는 서로 다른 타입을 하나의 함수로 처리합니다.

trait Summary {
    fn summarize(&self) -> String;
    fn word_count(&self) -> usize;

    // 기본 메서드: summarize 를 사용해 미리보기를 만듭니다.
    fn preview(&self) -> String {
        let text = self.summarize();
        let limit = 20;
        if text.chars().count() <= limit {
            text
        } else {
            let cut: String = text.chars().take(limit).collect();
            format!("{cut}…")
        }
    }
}

#[derive(Debug)]
struct Article {
    title: String,
    body: String,
}

#[derive(Debug)]
struct Video {
    title: String,
    transcript: String,
}

impl Summary for Article {
    fn summarize(&self) -> String {
        format!("{}: {}자", self.title, self.body.chars().count())
    }

    fn word_count(&self) -> usize {
        self.body.split_whitespace().count()
    }
}

impl Summary for Video {
    fn summarize(&self) -> String {
        format!("{} (영상)", self.title)
    }

    fn word_count(&self) -> usize {
        self.transcript.split_whitespace().count()
    }

    // 기본 미리보기는 영상에 어울리지 않으므로 재정의합니다.
    fn preview(&self) -> String {
        format!("▶ {}", self.title)
    }
}

// 인자 위치 impl Trait: 정적 디스패치
fn notify(item: &impl Summary) {
    println!("  알림: {}", item.preview());
}

// 제네릭 바운드: 같은 타입의 슬라이스
fn notify_all<T: Summary>(items: &[T]) {
    for item in items {
        println!("  - {} ({}단어)", item.summarize(), item.word_count());
    }
}

// 여러 바운드
fn report<T>(items: &[T])
where
    T: Summary + std::fmt::Debug,
{
    for item in items {
        println!("  {:?} → {}", item, item.summarize());
    }
}

fn main() {
    let article = Article {
        title: String::from("Rust 소유권"),
        body: String::from("소유권은 값의 주인을 하나로 정합니다. 빌림은 잠시 쓰는 것입니다."),
    };
    let video = Video {
        title: String::from("러스트 입문"),
        transcript: String::from("안녕하세요 오늘은 트레이트를 배웁니다"),
    };

    // 1) 각 타입의 구현
    println!("1) article: {}", article.summarize());
    println!("   video: {}", video.summarize());

    // 2) 기본 메서드와 재정의
    println!("2) article preview: {}", article.preview());
    println!("   video preview: {}", video.preview());

    // 3) 인자 위치 impl Trait
    println!("3) notify:");
    notify(&article);
    notify(&video);

    // 4) 제네릭 바운드
    println!("4) notify_all:");
    notify_all(std::slice::from_ref(&article));
    notify_all(std::slice::from_ref(&video));

    // 5) 여러 바운드 (Debug + Summary)
    let articles = vec![
        Article { title: String::from("A"), body: String::from("첫 번째 글") },
        Article { title: String::from("B"), body: String::from("두 번째 글") },
    ];
    println!("5) report:");
    report(&articles);

    // 6) 트레이트 메서드는 트레이트가 범위에 있어야 호출됩니다.
    let count = articles.iter().map(Summary::word_count).sum::<usize>();
    println!("6) 전체 단어 수: {count}");
}
