// hub: expect-fail
// 일부러 틀린 코드입니다: 눈에 잘 띄지 않는 곳에서 이동이 일어납니다.
// 오류 메시지에서 찾아볼 것
//   - E0382: "moved due to this implicit call to `.into_iter()`" — for 루프가 Vec 을 통째로 가져감
//   - E0507: "cannot move out of index of `Vec<String>`" — 인덱스로는 원소를 꺼내 갈 수 없음
//   - 각 오류의 help: 가 제안하는 해결책(& 붙이기, clone)과 그 대가
// 고친 뒤 실행해 보세요. 강의 본문에 여러 해결 전략이 있습니다.

fn main() {
    let orders = vec![String::from("A-1001"), String::from("A-1002"), String::from("A-1003")];
    for o in orders {
        println!("출고 처리: {o}");
    }
    println!("총 {}건 처리", orders.len());

    let customers = vec![String::from("kim"), String::from("lee")];
    let vip = customers[0];
    println!("VIP: {vip}");
}
