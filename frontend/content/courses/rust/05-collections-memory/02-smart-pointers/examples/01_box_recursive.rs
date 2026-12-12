// Box 로 재귀 자료구조를 만듭니다. 값은 힙에, Box 는 고정 크기 포인터입니다.
// 실행: rustc --edition 2024 examples/01_box_recursive.rs && ./01_box_recursive

use std::mem::size_of;

#[derive(Debug)]
enum Expr {
    Num(i64),
    Add(Box<Expr>, Box<Expr>),
    Mul(Box<Expr>, Box<Expr>),
    Neg(Box<Expr>),
}

fn eval(expr: &Expr) -> i64 {
    match expr {
        Expr::Num(n) => *n,
        Expr::Add(a, b) => eval(a) + eval(b),
        Expr::Mul(a, b) => eval(a) * eval(b),
        Expr::Neg(a) => -eval(a),
    }
}

fn depth(expr: &Expr) -> usize {
    match expr {
        Expr::Num(_) => 1,
        Expr::Add(a, b) | Expr::Mul(a, b) => 1 + depth(a).max(depth(b)),
        Expr::Neg(a) => 1 + depth(a),
    }
}

fn node_count(expr: &Expr) -> usize {
    match expr {
        Expr::Num(_) => 1,
        Expr::Add(a, b) | Expr::Mul(a, b) => 1 + node_count(a) + node_count(b),
        Expr::Neg(a) => 1 + node_count(a),
    }
}

// Box 없이 정의하면 컴파일되지 않습니다.
// enum Bad { Add(Bad, Bad) }  // error[E0072]: recursive type has infinite size

#[derive(Debug)]
enum List {
    Cons(i32, Box<List>),
    Nil,
}

fn sum_list(list: &List) -> i32 {
    match list {
        List::Cons(value, next) => value + sum_list(next),
        List::Nil => 0,
    }
}

fn main() {
    // (2 + 3) * -(4 - 1) 을 표현하는 트리
    let sub = Expr::Add(Box::new(Expr::Num(4)), Box::new(Expr::Neg(Box::new(Expr::Num(1)))));
    let expr = Expr::Mul(
        Box::new(Expr::Add(Box::new(Expr::Num(2)), Box::new(Expr::Num(3)))),
        Box::new(Expr::Neg(Box::new(sub))),
    );
    println!("1) 식 = {:?}", expr);
    println!("   eval = {}, 깊이 = {}, 노드 수 = {}", eval(&expr), depth(&expr), node_count(&expr));

    // 2) 크기 비교: Expr 은 가장 큰 variant 크기 + 태그입니다.
    //    Box<Expr> 는 포인터 크기(8바이트)라 재귀가 가능합니다.
    println!(
        "2) size_of::<Expr>()={} bytes, size_of::<Box<Expr>>()={} bytes",
        size_of::<Expr>(),
        size_of::<Box<Expr>>()
    );
    println!("   size_of::<Option<Box<Expr>>>()={} bytes (null 포인터 최적화)",
        size_of::<Option<Box<Expr>>>());

    // 3) 연결 리스트도 Box 로 만듭니다.
    let list = List::Cons(1, Box::new(List::Cons(2, Box::new(List::Cons(3, Box::new(List::Nil))))));
    println!("3) 리스트 합계 = {}", sum_list(&list));

    // 4) Box<dyn Fn> 은 크기가 다른 클로저를 같은 타입으로 담습니다.
    let double: Box<dyn Fn(i64) -> i64> = Box::new(|x| x * 2);
    let add_one: Box<dyn Fn(i64) -> i64> = Box::new(|x| x + 1);
    let pipeline = vec![double, add_one];
    let mut value = 10;
    for f in &pipeline {
        value = f(value);
    }
    println!("4) Box<dyn Fn> 파이프라인 결과 = {value}");
}
