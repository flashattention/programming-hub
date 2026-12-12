// React hooks 의 타입: useReducer, useState, useRef, useEffect
import React, { useEffect, useReducer, useRef, useState } from "react";
import { renderToStaticMarkup } from "react-dom/server";

// 1. reducer 는 순수 함수입니다. 상태와 액션을 판별 유니온으로 모델링합니다.
type CartItem = { sku: string; name: string; price: number; quantity: number };

type CartState = { items: CartItem[] };

type CartAction =
  | { type: "add"; item: Omit<CartItem, "quantity"> }
  | { type: "remove"; sku: string }
  | { type: "changeQuantity"; sku: string; quantity: number }
  | { type: "clear" };

function cartReducer(state: CartState, action: CartAction): CartState {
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

function total(state: CartState): number {
  return state.items.reduce((sum, item) => sum + item.price * item.quantity, 0);
}

// 2. useReducer 의 제네릭은 추론되지만, 초기 상태를 명시하면 실수를 줄일 수 있습니다.
function CartView() {
  const [state, dispatch] = useReducer(cartReducer, { items: [] });

  return (
    <section aria-label="장바구니">
      <p>총액: {total(state).toLocaleString("ko-KR")}원</p>
      <button type="button" onClick={() => dispatch({ type: "add", item: { sku: "KB-01", name: "키보드", price: 12000 } })}>
        키보드 담기
      </button>
      <button type="button" onClick={() => dispatch({ type: "clear" })}>비우기</button>
    </section>
  );
}

// 3. useState 의 제네릭은 초기값이 null 인 경우 반드시 필요합니다.
function SearchBox() {
  const [query, setQuery] = useState<string>("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // effect 는 브라우저에서만 실행됩니다. SSR 에서는 호출되지 않습니다.
    inputRef.current?.focus();
    return () => {
      // 정리 함수: 구독 해제·타이머 정리
    };
  }, []);

  return (
    <form role="search">
      <label htmlFor="q">검색</label>
      <input
        id="q"
        ref={inputRef}
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <output>{selectedId ?? "선택 없음"}</output>
      <button type="button" onClick={() => setSelectedId(query === "" ? null : "A-1001")}>
        선택
      </button>
    </form>
  );
}

// 4. SSR 에서도 useState·useReducer 의 초기 렌더는 실행됩니다. useEffect 는 실행되지 않습니다.
console.log(renderToStaticMarkup(<CartView />));
console.log(renderToStaticMarkup(<SearchBox />));

// 5. reducer 는 컴포넌트 밖에서 순수 함수로 테스트할 수 있습니다.
let state: CartState = { items: [] };
state = cartReducer(state, { type: "add", item: { sku: "KB-01", name: "키보드", price: 12000 } });
state = cartReducer(state, { type: "add", item: { sku: "KB-01", name: "키보드", price: 12000 } });
state = cartReducer(state, { type: "changeQuantity", sku: "KB-01", quantity: 3 });
console.log("reducer 결과:", state.items[0]?.quantity, total(state));
