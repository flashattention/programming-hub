// 실습: 장바구니 reducer 와 제네릭 DataTable
//
// 1. cartReducer(state, action)
//    - add: 같은 sku 가 있으면 quantity + 1, 없으면 quantity 1 로 추가
//    - remove: sku 삭제
//    - changeQuantity: 수량 변경. 0 이하이면 해당 항목 삭제
//    - clear: 빈 배열
//    - 모든 분기에서 새 객체를 반환하고 기존 state 를 변경하지 않습니다.
//
// 2. cartTotal(state)
//    - price * quantity 합계
//
// 3. DataTable<T>({ rows, columns, keyOf, caption, empty })
//    - <table> 안에 <caption>, <thead><th scope="col">, <tbody><td> 를 렌더링합니다.
//    - td 에 data-align={column.align ?? "left"} 를 넣습니다.
//    - rows 가 비어 있으면 empty(없으면 "표시할 항목이 없습니다")를 <p role="status"> 로 렌더링합니다.

import assert from "node:assert/strict";
import React, { type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";

export type CartItem = { sku: string; name: string; price: number; quantity: number };
export type CartState = { items: CartItem[] };

export type CartAction =
  | { type: "add"; item: Omit<CartItem, "quantity"> }
  | { type: "remove"; sku: string }
  | { type: "changeQuantity"; sku: string; quantity: number }
  | { type: "clear" };

export function cartReducer(state: CartState, action: CartAction): CartState {
  switch (action.type) {
    case "add": {
      const existing = state.items.find((item) => item.sku === action.item.sku);
      if (existing) {
        return {
          items: state.items.map((item) =>
            item.sku === action.item.sku ? { ...item, quantity: item.quantity + 1 } : item,
          ),
        };
      }
      return { items: [...state.items, { ...action.item, quantity: 1 }] };
    }
    case "remove":
      return { items: state.items.filter((item) => item.sku !== action.sku) };
    case "changeQuantity":
      if (action.quantity <= 0) {
        return { items: state.items.filter((item) => item.sku !== action.sku) };
      }
      return {
        items: state.items.map((item) =>
          item.sku === action.sku ? { ...item, quantity: action.quantity } : item,
        ),
      };
    case "clear":
      return { items: [] };
    default: {
      const exhaustive: never = action;
      return exhaustive;
    }
  }
}

export function cartTotal(state: CartState): number {
  return state.items.reduce((sum, item) => sum + item.price * item.quantity, 0);
}

export type Column<T> = {
  key: string;
  header: string;
  render: (row: T) => ReactNode;
  align?: "left" | "right";
};

export type DataTableProps<T> = {
  rows: T[];
  columns: ReadonlyArray<Column<T>>;
  keyOf: (row: T) => string;
  caption: string;
  empty?: ReactNode;
};

export function DataTable<T>({ rows, columns, keyOf, caption, empty }: DataTableProps<T>): ReactNode {
  if (rows.length === 0) {
    return <p role="status">{empty ?? "표시할 항목이 없습니다"}</p>;
  }
  return (
    <table>
      <caption>{caption}</caption>
      <thead>
        <tr>
          {columns.map((column) => (
            <th key={column.key} scope="col">{column.header}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={keyOf(row)}>
            {columns.map((column) => (
              <td key={column.key} data-align={column.align ?? "left"}>{column.render(row)}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const keyboard = { sku: "KB-01", name: "키보드", price: 12000 };

let state: CartState = { items: [] };
state = cartReducer(state, { type: "add", item: keyboard });
state = cartReducer(state, { type: "add", item: keyboard });
assert.equal(state.items.length, 1, "같은 sku 는 한 행으로 합쳐야 합니다");
assert.equal(state.items[0]?.quantity, 2, "같은 sku 를 다시 담으면 수량이 1 증가합니다");
assert.equal(state.items[0]?.price, 12000, "가격이 보존되어야 합니다");
assert.notEqual(state.items[0], keyboard, "원본 item 을 그대로 참조하면 안 됩니다");

state = cartReducer(state, { type: "changeQuantity", sku: "KB-01", quantity: 5 });
assert.equal(state.items[0]?.quantity, 5, "수량을 변경할 수 있어야 합니다");
assert.equal(cartTotal(state), 60000, "합계는 price * quantity 입니다");

state = cartReducer(state, { type: "changeQuantity", sku: "KB-01", quantity: 0 });
assert.equal(state.items.length, 0, "수량 0 은 항목 삭제입니다");

state = cartReducer(state, { type: "add", item: { sku: "MS-01", name: "마우스", price: 8000 } });
state = cartReducer(state, { type: "add", item: { sku: "KB-01", name: "키보드", price: 12000 } });
state = cartReducer(state, { type: "remove", sku: "MS-01" });
assert.deepEqual(state.items.map((item) => item.sku), ["KB-01"], "remove 는 해당 sku 만 지웁니다");

const cleared = cartReducer(state, { type: "clear" });
assert.equal(cleared.items.length, 0, "clear 는 빈 배열입니다");
assert.equal(state.items.length, 1, "clear 는 기존 state 를 변경하지 않습니다");

type Row = { id: string; amount: number };
const rows: Row[] = [
  { id: "A-1001", amount: 36000 },
  { id: "A-1002", amount: 12500 },
];

const html = renderToStaticMarkup(
  <DataTable
    rows={rows}
    keyOf={(row) => row.id}
    caption="최근 주문"
    columns={[
      { key: "id", header: "주문 번호", render: (row) => row.id },
      { key: "amount", header: "금액", align: "right", render: (row) => `${row.amount.toLocaleString("ko-KR")}원` },
    ]}
  />,
);

assert.ok(html.startsWith("<table>"), "table 로 시작해야 합니다");
assert.ok(html.includes("<caption>최근 주문</caption>"), "caption 이 있어야 합니다");
assert.ok(html.includes('scope="col"'), "헤더 셀에 scope=col 이 있어야 합니다");
assert.ok(html.includes("A-1001") && html.includes("36,000원"), "행 데이터가 렌더링되어야 합니다");
assert.ok(html.includes('data-align="right"'), "정렬 속성이 반영되어야 합니다");

const emptyHtml = renderToStaticMarkup(
  <DataTable rows={[] as Row[]} keyOf={(row) => row.id} caption="빈 표" columns={[]} />,
);
assert.ok(emptyHtml.includes('role="status"'), "빈 상태는 role=status 로 알려야 합니다");
assert.ok(emptyHtml.includes("표시할 항목이 없습니다"), "기본 빈 메시지가 있어야 합니다");

console.log("✅ 모든 테스트 통과!");
