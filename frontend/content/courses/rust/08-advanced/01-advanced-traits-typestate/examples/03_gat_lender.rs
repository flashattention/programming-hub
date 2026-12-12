// GAT(Generic Associated Type)로 빌린 데이터를 돌려주는 이터레이터 만들기
// `type Item<'a> where Self: 'a` 는 "호출 시점의 빌림 수명을 가진 항목"을 뜻합니다.

trait Lender {
    type Item<'a>
    where
        Self: 'a;

    fn next(&mut self) -> Option<Self::Item<'_>>;
}

struct Chunks<'data> {
    data: &'data [u8],
    offset: usize,
    size: usize,
}

impl<'data> Chunks<'data> {
    fn new(data: &'data [u8], size: usize) -> Self {
        Self {
            data,
            offset: 0,
            size,
        }
    }
}

impl<'data> Lender for Chunks<'data> {
    type Item<'a>
        = &'a [u8]
    where
        Self: 'a;

    fn next(&mut self) -> Option<Self::Item<'_>> {
        if self.offset >= self.data.len() {
            return None;
        }
        let end = usize::min(self.offset + self.size, self.data.len());
        let chunk = &self.data[self.offset..end];
        self.offset = end;
        Some(chunk)
    }
}

// GAT 덕분에 항목 타입이 self 의 빌림 수명에 묶입니다.
// 제네릭 함수는 항목 타입을 이름 붙이지 않고도 Lender 를 받을 수 있습니다.
fn count_chunks<L: Lender>(lender: &mut L) -> usize {
    let mut count = 0;
    while lender.next().is_some() {
        count += 1;
    }
    count
}

// 항목이 &[u8] 임을 알고 있다면 구체 타입으로 받아 합계를 낼 수 있습니다.
fn checksum(lender: &mut Chunks<'_>) -> u32 {
    let mut sum = 0;
    while let Some(chunk) = lender.next() {
        sum += chunk.iter().map(|b| u32::from(*b)).sum::<u32>();
    }
    sum
}

fn main() {
    let payload = b"ORDER-2026-12|SKU-91|QTY-3|AMOUNT-12900";
    let mut chunks = Chunks::new(payload, 9);

    println!("1) 9바이트씩 자르기:");
    let mut index = 0;
    while let Some(chunk) = chunks.next() {
        println!(
            "  [{index}] {:?} ({}B)",
            std::str::from_utf8(chunk).unwrap_or("<binary>"),
            chunk.len()
        );
        index += 1;
    }

    let mut again = Chunks::new(payload, 16);
    println!("2) 청크 수: {}", count_chunks(&mut again));
    let mut third = Chunks::new(payload, 16);
    println!("   체크섬: {}", checksum(&mut third));

    // 3) 항목은 빌린 슬라이스이므로 복사 없이 원본을 가리킵니다.
    let mut view = Chunks::new(payload, 7);
    if let Some(first) = view.next() {
        let ptr_in_payload = payload.as_ptr() as usize;
        let ptr_in_chunk = first.as_ptr() as usize;
        println!(
            "3) 같은 메모리? {} (offset {})",
            ptr_in_payload == ptr_in_chunk,
            ptr_in_chunk - ptr_in_payload
        );
    }
}
