// 정답: 카테고리 트리 — Rc 로 공유하고 Weak 로 부모를 가리키기
//
// 상품 카테고리는 부모가 자식을 소유하고, 자식은 부모를 약하게 참조합니다.
// 이렇게 해야 트리를 순회할 수 있으면서도 순환 참조로 메모리가 새지 않습니다.
// 아래 네 함수를 완성하세요. 지금은 빈 값을 돌려주어 채점에서 실패합니다.
//
// 1. total_products(node) -> u32 : 자기 상품 수 + 모든 자손의 상품 수
// 2. depth(node) -> usize : 루트까지의 간선 수. 루트는 0.
// 3. path(node) -> Vec<&'static str> : 루트에서 자기 자신까지의 이름 목록
// 4. find(node, name) -> Option<Rc<Category>> : 깊이 우선 탐색으로 이름이 같은 노드를 찾아
//    Rc 를 복제해 돌려줍니다. 없으면 None.
//
// category() 와 build_tree() 는 수정하지 마세요. parent 연결은 category() 가 처리합니다.

use std::cell::OnceCell;
use std::rc::{Rc, Weak};

#[derive(Debug)]
struct Category {
    name: &'static str,
    products: u32,
    parent: OnceCell<Weak<Category>>,
    children: Vec<Rc<Category>>,
}

fn category(name: &'static str, products: u32, children: Vec<Rc<Category>>) -> Rc<Category> {
    let node = Rc::new(Category { name, products, parent: OnceCell::new(), children });
    for child in &node.children {
        let _ = child.parent.set(Rc::downgrade(&node));
    }
    node
}

fn total_products(node: &Rc<Category>) -> u32 {
    node.products + node.children.iter().map(total_products).sum::<u32>()
}

fn depth(node: &Rc<Category>) -> usize {
    let mut level = 0;
    let mut current = Rc::clone(node);
    while let Some(parent) = current.parent.get().and_then(Weak::upgrade) {
        level += 1;
        current = parent;
    }
    level
}

fn path(node: &Rc<Category>) -> Vec<&'static str> {
    let mut names = vec![node.name];
    let mut current = Rc::clone(node);
    while let Some(parent) = current.parent.get().and_then(Weak::upgrade) {
        names.push(parent.name);
        current = parent;
    }
    names.reverse();
    names
}

fn find(node: &Rc<Category>, name: &str) -> Option<Rc<Category>> {
    if node.name == name {
        return Some(Rc::clone(node));
    }
    for child in &node.children {
        if let Some(found) = find(child, name) {
            return Some(found);
        }
    }
    None
}

fn build_tree() -> Rc<Category> {
    let laptop = category("노트북", 50, vec![]);
    let tablet = category("태블릿", 20, vec![]);
    let electronics = category("전자", 10, vec![laptop, tablet]);
    let kitchen = category("주방", 15, vec![]);
    let cleaning = category("청소", 8, vec![]);
    let living = category("생활", 5, vec![kitchen, cleaning]);
    category("전체", 5, vec![electronics, living])
}

fn main() {
    // ---- 자가 채점
    let root = build_tree();

    // 1. total_products
    assert_eq!(total_products(&root), 113, "total_products: 자기 상품과 모든 자손의 상품을 더해야 합니다");
    let empty = category("빈 카테고리", 7, vec![]);
    assert_eq!(total_products(&empty), 7, "total_products: 자식이 없으면 자기 상품만 셉니다");

    // 2. depth
    let electronics = &root.children[0];
    let laptop = &electronics.children[0];
    assert_eq!(depth(&root), 0, "depth: 루트의 깊이는 0 입니다");
    assert_eq!(depth(&electronics), 1, "depth: 전자는 루트의 자식이므로 1 입니다");
    assert_eq!(depth(&laptop), 2, "depth: 노트북은 2 입니다");

    // 3. path
    assert_eq!(path(&root), vec!["전체"], "path: 루트 경로는 자기 이름 하나입니다");
    assert_eq!(path(&laptop), vec!["전체", "전자", "노트북"], "path: 루트부터 자기까지의 이름이어야 합니다");
    assert_eq!(
        path(&root.children[1].children[1]),
        vec!["전체", "생활", "청소"],
        "path: 형제 노드의 경로도 확인하세요"
    );

    // 4. find
    let found = find(&root, "주방").expect("find: 주방 카테고리가 있어야 합니다");
    assert!(
        Rc::ptr_eq(&found, &root.children[1].children[0]),
        "find: 복사본이 아니라 트리 안의 같은 Rc 를 가리켜야 합니다"
    );
    assert_eq!(found.products, 15, "find: 찾은 노드의 데이터가 틀렸습니다");
    assert!(find(&root, "없는 카테고리").is_none(), "find: 없는 이름은 None 입니다");
    assert!(find(&root, "전체").is_some(), "find: 루트 자신도 찾을 수 있어야 합니다");

    // 5. Weak 와 소유권
    let found = find(&root, "노트북").unwrap();
    assert_eq!(Rc::strong_count(&found), 2, "찾은 Rc 는 트리와 found 가 함께 소유하므로 strong=2 입니다");
    drop(found);

    let temp = category("임시", 0, vec![category("잎", 1, vec![])]);
    let leaf = Rc::clone(&temp.children[0]);
    let weak = Rc::downgrade(&leaf);
    assert!(weak.upgrade().is_some(), "Weak 는 강한 소유자가 살아 있는 동안 upgrade 됩니다");
    drop(leaf);
    drop(temp);
    assert!(weak.upgrade().is_none(), "마지막 Rc 가 drop 되면 Weak::upgrade 는 None 이어야 합니다");

    println!("✅ 모든 테스트 통과!");
}
