// 스택과 힙, 그리고 String
// 정수처럼 크기가 고정된 값은 스택에, 길이가 변하는 String 의 내용은 힙에 놓입니다.

fn main() {
    // 문자열 리터럴(&str): 프로그램 바이너리에 박혀 있는 고정 텍스트. 바꿀 수 없습니다.
    let greeting = "주문이 접수되었습니다";
    println!("리터럴: {greeting}");

    // String: 힙에 저장되어 늘리고 줄일 수 있는 문자열
    let mut log = String::from("[order] ");
    println!("처음  : len={:>2}, capacity={:>2} → {log:?}", log.len(), log.capacity());
    log.push_str("#1042 paid");
    println!("추가 후: len={:>2}, capacity={:>2} → {log:?}", log.len(), log.capacity());
    log.push_str(", shipped");
    println!("추가 후: len={:>2}, capacity={:>2} → {log:?}", log.len(), log.capacity());
    // capacity 가 len 보다 크거나 같습니다. 공간이 모자라면 더 큰 힙 공간을 새로 빌려 옮깁니다.

    // String 값 자체(스택에 놓이는 부분)는 항상 24바이트입니다: 포인터 + 길이 + 용량.
    // 내용이 1글자든 1만 글자든 이 크기는 같고, 실제 글자들은 힙에 있습니다.
    println!("String 의 스택 크기: {}바이트", size_of::<String>());
    let long = "x".repeat(10_000);
    println!("10,000자 String 의 스택 크기: {}바이트 (len={})", size_of_val(&long), long.len());

    // 정수·bool 같은 값은 통째로 스택에 놓입니다.
    println!("u64 크기: {}바이트, bool 크기: {}바이트", size_of::<u64>(), size_of::<bool>());

    // 범위(scope)가 끝나면 주인이 값을 해제합니다(drop).
    {
        let temp = String::from("임시 버퍼");
        println!("블록 안: {temp}");
    } // ← 여기서 temp 의 힙 메모리가 자동으로 해제됩니다. free 를 부를 필요가 없습니다.
    // println!("{temp}"); // 주석을 풀면 오류: temp 는 이미 범위를 벗어났습니다.

    // drop 시점을 눈으로 보기: Drop 트레이트(4모듈에서 배움)로 해제될 때 메시지를 출력합니다.
    struct Connection(&'static str);
    impl Drop for Connection {
        fn drop(&mut self) {
            println!("  ← {} 연결 해제(drop)", self.0);
        }
    }
    println!("main 블록 시작");
    let _db = Connection("DB");
    {
        let _cache = Connection("캐시");
        println!("  안쪽 블록 끝");
    }
    println!("main 끝 — 이제 _db 가 해제됩니다");
}
