// 크기와 정렬: 필드 순서가 만드는 패딩, enum 태그, niche 최적화를 확인합니다.
// 실행: rustc --edition 2024 examples/01_layout_sizes.rs && ./01_layout_sizes

use std::mem::{align_of, offset_of, size_of};

#[derive(Debug)]
struct Unpacked {
    flag: u8,  // 1바이트
    id: u64,   // 8바이트 정렬 → 앞에 7바이트 패딩
    kind: u8,  // 1바이트
}

#[derive(Debug)]
struct Packed {
    id: u64,
    flag: u8,
    kind: u8,
}

#[repr(C)]
#[derive(Debug)]
struct CUnpacked {
    flag: u8,
    id: u64,
    kind: u8,
}

#[derive(Debug)]
enum Shape {
    Point,
    Circle(f64),
    Rect(f64, f64),
}

fn main() {
    // 1) 필드 순서만 바꿔도 크기가 달라집니다.
    println!(
        "1) Unpacked size={} align={}, Packed size={} align={}",
        size_of::<Unpacked>(),
        align_of::<Unpacked>(),
        size_of::<Packed>(),
        align_of::<Packed>()
    );
    println!(
        "   offset: flag={}, id={}, kind={}",
        offset_of!(Unpacked, flag),
        offset_of!(Unpacked, id),
        offset_of!(Unpacked, kind)
    );
    // repr(C) 는 선언 순서를 유지하므로 패딩이 그대로 남습니다.
    println!(
        "2) repr(C) Unpacked size={}, offset id={}",
        size_of::<CUnpacked>(),
        offset_of!(CUnpacked, id)
    );

    // 2) enum 은 가장 큰 variant + 태그(보통 8바이트 정렬)입니다.
    println!(
        "3) Shape size={} (Circle f64=8 + 태그), Option<Shape> size={}",
        size_of::<Shape>(),
        size_of::<Option<Shape>>()
    );

    // 3) niche 최적화: null 이 될 수 없는 포인터 타입은 Option 에서 추가 공간이 없습니다.
    println!("4) size_of::<&u8>()={}", size_of::<&u8>());
    println!("   size_of::<Option<&u8>>()={}", size_of::<Option<&u8>>());
    println!("   size_of::<Box<u8>>()={}", size_of::<Box<u8>>());
    println!("   size_of::<Option<Box<u8>>>()={}", size_of::<Option<Box<u8>>>());
    println!("   size_of::<Option<u64>>()={} (niche 없음 → 태그 필요)", size_of::<Option<u64>>());

    // 4) 컨테이너 자체의 크기: Vec/String 은 포인터+길이+용량(24), Box<[T]> 는 포인터+길이(16).
    println!(
        "5) Vec<u8>={}, String={}, Box<[u8]>={}, &[u8]={}",
        size_of::<Vec<u8>>(),
        size_of::<String>(),
        size_of::<Box<[u8]>>(),
        size_of::<&[u8]>()
    );

    // 5) bool 은 1바이트, [bool; 8] 은 8바이트입니다. 비트 플래그가 필요하면 별도 설계가 필요합니다.
    println!("6) bool={}, [bool; 8]={}", size_of::<bool>(), size_of::<[bool; 8]>());

    // 6) 정렬: u64 는 8의 배수 주소에 놓여야 합니다. 그래서 구조체 정렬도 8이 됩니다.
    println!("7) align_of::<u64>()={}, align_of::<u8>()={}", align_of::<u64>(), align_of::<u8>());
}
