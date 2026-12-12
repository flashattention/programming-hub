// Rc 로 여러 곳에서 소유하고, Weak 로 부모를 가리켜 순환 참조를 끊습니다.
// 실행: rustc --edition 2024 examples/02_rc_weak.rs && ./02_rc_weak

use std::cell::OnceCell;
use std::rc::{Rc, Weak};

#[derive(Debug)]
struct Node {
    name: &'static str,
    /// 부모는 Weak 로만 가리킵니다. 자식이 부모를 강하게 소유하면 서로를 영원히 붙잡습니다.
    parent: OnceCell<Weak<Node>>,
    children: Vec<Rc<Node>>,
}

fn node(name: &'static str, children: Vec<Rc<Node>>) -> Rc<Node> {
    let node = Rc::new(Node { name, parent: OnceCell::new(), children });
    // 부모 Rc 가 완성된 뒤 자식의 parent 를 약하게 연결합니다.
    for child in &node.children {
        let _ = child.parent.set(Rc::downgrade(&node));
    }
    node
}

fn total_nodes(node: &Rc<Node>) -> usize {
    1 + node.children.iter().map(total_nodes).sum::<usize>()
}

fn depth(node: &Rc<Node>) -> usize {
    let mut depth = 0;
    let mut current = Rc::clone(node);
    while let Some(parent) = current.parent.get().and_then(Weak::upgrade) {
        depth += 1;
        current = parent;
    }
    depth
}

fn path(node: &Rc<Node>) -> Vec<&'static str> {
    let mut names = vec![node.name];
    let mut current = Rc::clone(node);
    while let Some(parent) = current.parent.get().and_then(Weak::upgrade) {
        names.push(parent.name);
        current = parent;
    }
    names.reverse();
    names
}

fn main() {
    let laptop = node("노트북", vec![]);
    let tablet = node("태블릿", vec![]);
    let electronics = node("전자", vec![Rc::clone(&laptop), tablet]);
    let kitchen = node("주방", vec![]);
    let living = node("생활", vec![kitchen]);
    let root = node("전체", vec![electronics, living]);

    println!("1) 노드 수 = {}, 노트북 깊이 = {}", total_nodes(&root), depth(&laptop));
    println!("2) 노트북 경로 = {:?}", path(&laptop));

    // 3) Rc::strong_count 로 공유 소유자 수를 확인합니다.
    //    laptop 은 root → electronics → children 과 지역 변수에서 함께 소유합니다.
    println!(
        "3) laptop strong={}, weak={}",
        Rc::strong_count(&laptop),
        Rc::weak_count(&laptop)
    );
    let extra = Rc::clone(&laptop);
    println!("   clone 후 strong={}", Rc::strong_count(&laptop));
    drop(extra);
    println!("   drop 후 strong={}", Rc::strong_count(&laptop));

    // 4) Weak 는 값을 소유하지 않으므로 강한 소유자가 모두 사라지면 upgrade 가 None 입니다.
    let shared = Rc::new(vec![1, 2, 3]);
    let weak: Weak<Vec<i32>> = Rc::downgrade(&shared);
    println!("4) upgrade 전 = {:?}", weak.upgrade().map(|v| v.len()));
    drop(shared);
    println!("   strong 소유자 drop 후 upgrade = {:?}", weak.upgrade().map(|v| v.len()));

    // 5) 순환 참조를 만들면 메모리가 해제되지 않습니다. 아래 주석을 풀면 strong_count 가 2 로 남습니다.
    //    parent 를 Rc<Node> 로 바꾸는 순간 root 와 electronics 가 서로를 붙잡습니다.
    println!("5) root strong={}, weak={}", Rc::strong_count(&root), Rc::weak_count(&root));
}
