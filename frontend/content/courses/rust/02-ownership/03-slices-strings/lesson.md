---
title: "슬라이스와 문자열"
summary: "컬렉션의 연속된 일부를 빌리는 슬라이스 &[T] 와 문자열 슬라이스 &str 을 배웁니다. String 과 &str 의 역할 차이, 매개변수로 &str·&[T] 를 받는 이유, 슬라이스가 원본을 붙잡아 생기는 E0502·E0505, 그리고 UTF-8 문자열을 바이트로 자를 때의 패닉(E0277 포함)을 직접 겪고, 할당 없이 문자열을 다루는 API 를 익힙니다."
duration: 60
level: 초급
tags: [rust, slices, str, String, utf-8, E0502, E0505, E0277]
requiresKey: false
objectives:
  - "&[T] 와 &str 이 (주소, 길이) 참조라는 것을 설명하고, 범위 문법으로 슬라이스를 만들 수 있다"
  - String 과 &str 의 역할을 구분하고, 함수 매개변수·반환 타입으로 무엇을 쓸지 판단할 수 있다
  - 슬라이스가 원본을 빌려 생기는 E0502·E0505 를 순서 변경·소유 사본·인덱스 저장 중 알맞은 방법으로 고칠 수 있다
  - UTF-8 문자열에서 바이트·글자를 구분하고, 패닉 없이 글자 단위로 자르는 코드를 작성할 수 있다
  - 할당하는 문자열 API 와 할당하지 않는 API 를 구분해 로그 파서를 할당 없이 작성할 수 있다
---

## 왜 필요한가요?

두 가지 장면에서 시작합니다.

첫째, 하루 1GB 의 서비스 로그를 훑어 경고(WARN) 이상의 줄만 서비스별로 세는 도구를 만든다고 합시다. 줄마다 시각·레벨·서비스·메시지를 `String` 으로 잘라 담으면, 한 줄에 네 번씩 힙 할당이 일어납니다. 줄이 1,000만 개면 4,000만 번입니다. 그런데 생각해 보면 필요한 글자들은 이미 메모리에 읽어 둔 줄 안에 다 있습니다. "그 줄의 5번째 바이트부터 4바이트"라고 가리키기만 하면 복사할 필요가 없습니다. 이것이 슬라이스(slice)입니다.

둘째, 푸시 알림 미리보기를 "앞 30바이트"로 잘랐더니 영어 메시지는 잘 되다가 한글 메시지에서 서버가 패닉으로 죽은 사고입니다. 한글은 한 글자가 3바이트라 30바이트 지점이 글자 한가운데일 수 있기 때문입니다. Rust 의 문자열은 언제나 올바른 UTF-8 이어야 하므로, 글자를 반으로 쪼개는 자르기를 허용하지 않습니다.

이번 강의는 이 두 가지, **복사 없이 일부를 빌리는 법**과 **UTF-8 을 올바르게 다루는 법**을 다룹니다. 지난 강의 [참조와 빌림](/courses/rust/02-ownership/02-references-borrowing)의 빌림 규칙이 슬라이스에도 그대로 적용된다는 점이 핵심입니다.

## 핵심 개념 1: 슬라이스 &[T] — 일부를 가리키는 참조

슬라이스는 연속된 원소들의 일부를 빌리는 참조입니다. 범위 문법으로 만듭니다.

```rust
let daily = vec![120, 80, 300, 45, 210, 99, 150];
let weekdays = &daily[0..5];   // 0~4번 원소
let weekend  = &daily[5..];    // 5번부터 끝까지
let all      = &daily[..];     // 전체
```

`&daily[0..5]` 는 아무것도 복사하지 않습니다. 슬라이스 참조는 **(시작 주소, 길이)** 두 칸으로 이루어진 "넓은 포인터(fat pointer)"이고, 64비트 시스템에서 16바이트입니다. `weekdays.as_ptr()` 은 `daily` 의 힙 버퍼 주소와 같습니다.

```mermaid
flowchart LR
    subgraph S["스택"]
        V["daily: Vec<br/>ptr · len=7 · cap=7"]
        W["weekdays: &[u32]<br/>ptr · len=5"]
        E["weekend: &[u32]<br/>ptr · len=2"]
    end
    subgraph H["힙 버퍼"]
        B0["120"] --- B1["80"] --- B2["300"] --- B3["45"] --- B4["210"] --- B5["99"] --- B6["150"]
    end
    V --> B0
    W --> B0
    E --> B5
```

`&[T]` 의 진짜 힘은 **한 함수가 여러 출처를 받을 수 있다**는 것입니다.

```rust
fn sum(amounts: &[u32]) -> u32 { /* ... */ }

sum(&daily);         // &Vec<u32> → &[u32] 로 자동 변환
sum(&[1, 2, 3]);     // 배열
sum(&daily[1..3]);   // 일부
```

`&Vec<u32>` 를 받는 함수는 Vec 만 받을 수 있지만, `&[u32]` 를 받는 함수는 Vec, 배열, 그 일부를 모두 받습니다. `&Vec<T>` 가 `&[T]` 로 바뀌는 것은 역참조 강제 변환(deref coercion)이라는 규칙 덕분입니다(4모듈 표준 트레이트에서 자세히). 그래서 현업 코드에서는 읽기 전용 매개변수로 `&Vec<T>` 를 쓰지 않습니다. clippy 도 `ptr_arg` 경고로 `&[T]` 를 권합니다.

슬라이스에는 유용한 메서드가 많습니다. `first()`/`last()`(빈 슬라이스면 `None`), `get(i)`(범위 밖이면 패닉 대신 `None`), `split_at(mid)`, `chunks(n)`(n개씩 묶기), `windows(n)`(n개씩 겹쳐 보기), 그리고 지난 강의에서 E0499 의 help 가 제안했던 `split_at_mut(mid)` 가 있습니다. `split_at_mut` 는 겹치지 않는 두 조각을 각각 가변으로 빌려 주므로, 같은 Vec 의 두 칸을 동시에 고칠 때 씁니다.

▶ 오른쪽 IDE의 `examples/01_slices_basics.rs` 를 실행해 보세요. 슬라이스가 원본 버퍼를 가리킨다는 것, 한 함수가 Vec·배열·일부를 모두 받는 것, 참조 크기(16바이트 vs 8바이트)를 확인할 수 있습니다.

## 핵심 개념 2: String 과 &str

`&str` 은 **UTF-8 바이트의 슬라이스**입니다. `String` 이 `Vec<u8>`(+ UTF-8 보장)이라면, `&str` 은 `&[u8]`(+ UTF-8 보장)에 해당합니다.

| | `String` | `&str` |
|---|---|---|
| 소유 | 소유한다 (해제 책임) | 빌린다 |
| 크기 변경 | `push_str`, `push`, `clear` 가능 | 불가 (읽기 전용 창) |
| 메모리 | 스택 24바이트 + 힙 | 16바이트 (주소, 길이) |
| 어디서 오나 | `String::from`, `format!`, `to_string()`, 파일 읽기 | 리터럴, `&s[..]`, `trim()`/`split()` 결과 |
| 함수에서 | 저장하거나 새로 만들어 반환할 때 | 읽기만 할 때의 매개변수, 입력의 일부를 반환할 때 |

문자열 리터럴 `"kim"` 의 타입은 `&'static str` 입니다. 실행 파일 안에 박혀 있는 바이트를 가리키며, 프로그램이 끝날 때까지 유효합니다(`'static` 은 라이프타임 강의에서). 그래서 `String` 자리에 리터럴을 그대로 넣으면 타입이 맞지 않습니다.

```text
error[E0308]: mismatched types
 --> main.rs:2:24
  |
2 |     let name: String = "kim";
  |               ------   ^^^^^ expected `String`, found `&str`
  |               |
  |               expected due to this
  |
help: try using a conversion method
  |
2 |     let name: String = "kim".to_string();
  |                             ++++++++++++
```

변환 방향을 정리해 두면 헷갈리지 않습니다.

- **&str → String (할당)**: `s.to_string()`, `String::from(s)`, `s.to_owned()` — 모두 같은 일을 합니다.
- **String → &str (할당 없음)**: `&s`(자동 변환), `s.as_str()`, `&s[..]`.

함수 매개변수는 `&String` 대신 `&str` 로 받습니다. `&str` 로 받으면 `String`(`&s` 로), 리터럴, 다른 문자열의 일부를 모두 받을 수 있습니다. 반환 타입은 다음 기준으로 고릅니다. **입력 문자열의 일부를 돌려주면 `&str`**, **새로 만든 문자열을 돌려주면 `String`**. 지난 강의에서 본 것처럼, 함수 안에서 만든 문자열의 참조는 돌려줄 수 없습니다.

## 핵심 개념 3: 슬라이스도 빌림이다

슬라이스는 원본을 빌린 참조이므로, 슬라이스가 살아 있는 동안 원본을 바꾸거나 이동시킬 수 없습니다.

```rust
fn first_word(s: &str) -> &str {
    s.split(' ').next().unwrap_or("")
}

let mut line = String::from("WARN 재고 부족");
let level = first_word(&line);
line.clear();
println!("레벨: {level}");
```

```text
error[E0502]: cannot borrow `line` as mutable because it is also borrowed as immutable
  --> 02_slice_borrow_error.rs:21:5
   |
20 |     let level = first_word(&line);
   |                            ----- immutable borrow occurs here
21 |     line.clear();
   |     ^^^^^^^^^^^^ mutable borrow occurs here
22 |     println!("레벨: {level}");
   |                      ----- immutable borrow later used here
```

첫 번째 지점이 `level` 이 아니라 `&line` 을 가리킨다는 데 주목하세요. `first_word` 가 돌려준 `&str` 은 `line` 의 일부이므로, 컴파일러는 "`level` 이 살아 있는 동안 `line` 이 빌려진 상태"로 봅니다. 함수 시그니처 `fn first_word(s: &str) -> &str` 만 보고 "결과는 입력을 빌린다"는 것을 알아내는 규칙이 라이프타임 생략인데, 이것은 다음 두 강의의 주제입니다.

이 검사가 없다면 어떻게 될까요? `clear()` 는 길이를 0 으로 만들 뿐 버퍼를 해제하지 않으니 당장은 옛 글자가 남아 있을 수도 있지만, 이어서 `push_str` 이 들어오면 `level` 은 엉뚱한 글자를 가리킵니다. 다른 언어에서 "가끔 이상한 값이 찍히는" 버그가 바로 이것입니다.

조각들을 모아 둔 경우도 마찬가지입니다.

```text
error[E0505]: cannot move out of `raw` because it is borrowed
  --> 02_slice_borrow_error.rs:26:12
   |
24 |     let raw = String::from("1042,kim,39000");
   |         --- binding `raw` declared here
25 |     let fields: Vec<&str> = raw.split(',').collect();
   |                             --- borrow of `raw` occurs here
26 |     upload(raw);
   |            ^^^ move out of `raw` occurs here
27 |     println!("주문번호: {}", fields[0]);
   |                              ------ borrow later used here
```

`fields` 의 조각 하나하나가 `raw` 를 빌리고 있으니, `raw` 를 `upload` 에 넘겨 해제되게 할 수 없습니다. 고치는 방법은 세 가지이고 대가가 다릅니다.

| 방법 | 코드 | 대가 | 언제 |
|---|---|---|---|
| 순서 바꾸기 | 조각을 다 쓴 뒤 `upload(raw)` | 없음 | 조각이 그때까지만 필요할 때 |
| 소유 사본 | `let id = fields[0].to_string();` | 조각마다 할당 | 조각이 원본보다 오래 살아야 할 때 |
| 위치 저장 | `let id_range = 0..4;` 후 나중에 `&raw[id_range]` | 위치 계산 코드, 원본이 바뀌면 무효 | 원본을 계속 소유하는 쪽에서 나중에 다시 꺼낼 때 |

"원본보다 오래 살아야 하나?"가 판단 기준입니다. 로그 한 줄을 파싱해 바로 집계하고 버린다면 슬라이스로 충분합니다. 파싱 결과를 구조체에 담아 오래 보관한다면 소유 사본이 필요하거나, 원본과 결과를 함께 묶는 설계가 필요합니다. 후자는 [라이프타임 심화](/courses/rust/02-ownership/05-lifetimes-advanced)에서 구조체로 다룹니다.

▶ 오른쪽 IDE의 `examples/02_slice_borrow_error.rs` 를 실행해 두 오류를 보고, 표의 방법으로 각각 고쳐 보세요.

## 핵심 개념 4: UTF-8 — 바이트, 글자, 그리고 패닉

Rust 의 `String`/`&str` 은 UTF-8 로 인코딩된 바이트열이고, **길이와 인덱스는 모두 바이트 단위**입니다. 영문자·숫자는 1바이트, 한글은 3바이트, 이모지는 보통 4바이트입니다.

```text
"배송 완료 OK": len()=16바이트, chars().count()=8글자
   바이트 위치  0: '배' (3바이트)
   바이트 위치  3: '송' (3바이트)
   바이트 위치  6: ' ' (1바이트)
   바이트 위치  7: '완' (3바이트)
```

### 정수 하나로는 인덱싱할 수 없다

```text
error[E0277]: the type `str` cannot be indexed by `{integer}`
 --> main.rs:3:18
  |
3 |     let c = code[0];
  |                  ^ string indices are ranges of `usize`
  |
  = help: the trait `SliceIndex<str>` is not implemented for `{integer}`
  = note: you can use `.chars().nth()` or `.bytes().nth()`
          for more information, see chapter 8 in The Book: <https://doc.rust-lang.org/book/ch08-02-strings.html#indexing-into-strings>
```

(뒤에 표준 라이브러리 내부를 가리키는 note 가 몇 줄 더 붙는데, 생략했습니다.) `code[0]` 이 "첫 바이트"인지 "첫 글자"인지 모호하고, 첫 글자를 뜻한다면 UTF-8 에서는 앞에서부터 세어야 하므로 O(1) 이 아닙니다. 그래서 Rust 는 아예 막고 의도를 명시하게 합니다. note 가 말하듯 글자는 `code.chars().nth(0)`, 바이트는 `code.as_bytes()[0]` 또는 `code.bytes().nth(0)` 입니다.

### 범위 자르기는 글자 경계여야 한다

범위로 자르는 `&s[a..b]` 는 허용되지만, `a` 와 `b` 가 글자 경계가 아니면 **실행 중 패닉**합니다. 컴파일러는 문자열 내용을 모르기 때문입니다.

```rust
let msg = "배송 완료";
let head = &msg[0..4];   // '송' 의 한가운데
```

```text
thread 'main' (1208322) panicked at main.rs:3:20:
end byte index 4 is not a char boundary; it is inside '송' (bytes 3..6 of string)
```

패닉 메시지는 매우 친절합니다. 4번 바이트가 '송'(3~6번 바이트) 안쪽이라고 정확히 알려 줍니다. 하지만 이것은 서버가 죽은 뒤의 이야기입니다. 사용자 입력처럼 내용을 모르는 문자열을 자를 때는 다음 도구를 씁니다.

- `s.get(a..b)` — 경계가 아니면 패닉 대신 `None`.
- `s.is_char_boundary(i)` — 경계인지 미리 확인.
- `s.char_indices()` — `(바이트 위치, 글자)` 쌍을 차례로 줍니다. "앞에서 n 글자"를 자르려면 n 번째 글자의 바이트 위치를 찾으면 됩니다.

```rust
fn preview(text: &str, max_chars: usize) -> &str {
    match text.char_indices().nth(max_chars) {
        Some((byte_pos, _)) => &text[..byte_pos],  // n번째 글자 직전까지
        None => text,                               // n글자 이하
    }
}
```

`match` 는 3모듈에서 자세히 배우지만, 여기서는 "n 번째 글자가 있으면 그 직전까지, 없으면 전체"로 읽으면 됩니다. 이 함수는 할당 없이 원본의 일부를 돌려줍니다.

> [!WARNING]
> `chars()` 의 한 단위인 `char` 는 유니코드 코드 포인트(code point)이지, 사람이 보는 "한 글자"와 항상 같지는 않습니다. 국기 이모지나 피부색이 붙은 이모지, 조합형 문자는 여러 코드 포인트로 이루어집니다. 사람이 보는 글자 단위(grapheme cluster)가 필요하면 `unicode-segmentation` 같은 크레이트를 씁니다. 이번 강의의 실습 환경에는 없으니 개념만 알아 두세요. 완성형 한글은 한 글자가 한 `char` 입니다.

▶ 오른쪽 IDE의 `examples/03_utf8_strings.rs` 를 실행해 보세요. 바이트와 글자 수의 차이, `get` 과 `is_char_boundary`, 글자 단위로 안전하게 자르기, 그리고 아래의 문자열 API 들을 한 번에 볼 수 있습니다.

## 핵심 개념 5: 문자열 API — 할당하는 것과 하지 않는 것

문자열 메서드는 결과가 원본의 일부인지, 새 문자열인지로 나눠 기억하면 성능을 예측할 수 있습니다.

| 할당 없음 (원본의 `&str` 을 돌려줌) | 할당 있음 (새 `String`) |
|---|---|
| `trim`, `trim_start`, `trim_end` | `to_uppercase`, `to_lowercase` |
| `split`, `splitn`, `split_whitespace`, `lines` | `replace`, `replacen` |
| `split_once`, `strip_prefix`, `strip_suffix` | `format!`, `to_string`, `repeat` |
| `find`, `contains`, `starts_with`(위치·bool) | `collect::<String>()` |
| `parse::<u32>()` (숫자로 변환, 문자열 할당 없음) | `+` 연산자(왼쪽 String 의 버퍼를 재사용, 모자라면 재할당) |

로그 한 줄 `"2026-12-01T10:15:00 WARN payment 결제 지연: 3초"` 를 나누는 코드를 보면 왼쪽 열의 도구만으로 충분합니다.

```rust
let mut parts = line.trim().splitn(4, ' ');   // 최대 4조각: 마지막 조각은 공백 포함 나머지 전부
let ts = parts.next();        // Some("2026-12-01T10:15:00")
let level = parts.next();     // Some("WARN")
let service = parts.next();   // Some("payment")
let message = parts.next();   // Some("결제 지연: 3초")
```

`splitn` 이 돌려주는 반복자(iterator)는 `next()` 를 부를 때마다 다음 조각을 `Option<&str>` 으로 줍니다(반복자는 4모듈에서). 네 조각 모두 `line` 을 빌린 슬라이스이므로 할당이 0번입니다. 이렇게 파싱한 뒤 정말 오래 보관할 것만 골라 `to_string()` 하면, 1,000만 줄 로그에서 할당 4,000만 번이 "필요한 만큼"으로 줄어듭니다.

`+` 연산자에는 소유권 함정이 하나 있습니다. `let s2 = s + " paid";` 는 `s` 를 이동시킵니다. `+` 가 왼쪽 `String` 의 버퍼를 재사용하기 위해 소유권을 가져가기 때문입니다. 오른쪽은 `&str` 이어야 하므로 두 `String` 을 더할 때는 `a + &b` 로 씁니다. 여러 조각을 이을 때는 `format!` 이 가장 읽기 쉽습니다.

## 실무에서는

- **매개변수는 `&str`, `&[T]`.** 읽기 전용 매개변수로 `&String`, `&Vec<T>` 를 쓸 이유는 거의 없습니다. 호출하는 쪽의 선택지를 넓히고, 테스트에서 리터럴을 바로 넘길 수 있습니다.
- **입력의 조각을 돌려주는 함수는 `&str` 을 돌려줍니다.** 파서, 토크나이저, 필드 추출기가 대표적입니다. 이렇게 하면 "필요하면 호출하는 쪽이 `to_string()` 한다"는 선택권이 생기고, 필요 없는 할당이 사라집니다. 반대로 결과를 정규화(소문자화, 공백 정리)해야 한다면 새 `String` 을 돌려줍니다. 둘을 상황에 따라 섞는 `Cow<str>` 는 [메모리 레이아웃과 성능](/courses/rust/05-collections-memory/04-memory-layout-performance)에서 봅니다.
- **사용자에게 보이는 텍스트는 바이트로 자르지 않습니다.** 미리보기, 말줄임, 마스킹, 고정폭 출력은 `chars()`/`char_indices()` 로 처리합니다. 바이트 길이 제한(DB 컬럼, 프로토콜)은 글자 경계에서 자르도록 `is_char_boundary` 로 뒤로 물러서는 코드를 씁니다.
- **ASCII 프로토콜은 바이트로.** HTTP 헤더, CSV 구분자, 고정 형식 코드처럼 ASCII 만 다루는 경우에는 `as_bytes()` 로 바이트를 직접 보는 것이 빠르고 명확합니다.
- **빈 문자열과 공백을 테스트합니다.** 파서 버그의 대부분은 빈 줄, 앞뒤 공백, 구분자가 연달아 오는 경우(`"a,,b"`)에서 나옵니다. 이번 과제의 채점도 이런 입력을 넣습니다.

## 정리

- 슬라이스 `&[T]` 는 연속된 원소의 일부를 빌리는 (주소, 길이) 참조이고, 복사가 일어나지 않습니다. `&str` 은 UTF-8 바이트의 슬라이스입니다.
- `String` 은 소유하고 늘릴 수 있는 문자열, `&str` 은 빌린 읽기 전용 창입니다. 매개변수는 `&str`/`&[T]`, 반환은 입력의 일부면 `&str`, 새로 만들면 `String` 입니다.
- 슬라이스도 빌림이라 살아 있는 동안 원본을 바꾸거나(E0502) 이동시킬 수(E0505) 없습니다. 순서 바꾸기·소유 사본·위치 저장 중에서 "원본보다 오래 살아야 하나?"를 기준으로 고릅니다.
- 문자열 길이와 인덱스는 바이트 단위입니다. 정수 인덱싱은 E0277 로 막히고, 범위 자르기는 글자 경계가 아니면 패닉합니다. `get`, `is_char_boundary`, `char_indices` 로 안전하게 자릅니다.
- `trim`·`split`·`find`·`strip_prefix` 등은 할당이 없고, `to_uppercase`·`replace`·`format!` 등은 새 String 을 만듭니다.

## 다음 강의

`fn first_word(s: &str) -> &str` 에서 컴파일러는 "결과가 `s` 를 빌린다"는 것을 어떻게 알았을까요? 그리고 `&str` 을 두 개 받아 그중 하나를 돌려주는 함수는 왜 그냥은 컴파일되지 않을까요? 다음 강의 [라이프타임 기초](/courses/rust/02-ownership/04-lifetimes-basics)에서 라이프타임 표기 `'a` 를 읽고 쓰는 법과 E0106·E0597·E0515·E0716 을 다룹니다.

## 더 읽을거리

- [The Rust Programming Language — 4.3 The Slice Type](https://doc.rust-lang.org/book/ch04-03-slices.html)
- [The Rust Programming Language — 8.2 Storing UTF-8 Encoded Text with Strings](https://doc.rust-lang.org/book/ch08-02-strings.html)
- [std::primitive::str 문서](https://doc.rust-lang.org/std/primitive.str.html), [std::primitive::slice 문서](https://doc.rust-lang.org/std/primitive.slice.html)
- [clippy lint: ptr_arg](https://rust-lang.github.io/rust-clippy/master/index.html#ptr_arg)
