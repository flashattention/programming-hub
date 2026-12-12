// 실습: Zustand 장바구니와 Query 캐시 무효화
//
// 1. createCartStore()
//    - items: CartItem[]
//    - add(item): 같은 sku 면 quantity + 1, 없으면 quantity 1 로 추가
//    - remove(sku), setQuantity(sku, quantity) (0 이하이면 삭제), clear()
//    - 모든 액션은 불변 업데이트로 새 state 를 만듭니다.
//    - zustand/vanilla 의 createStore 를 사용하세요.
//
// 2. orderKeys
//    - all: ["orders"]
//    - list(status): ["orders", "list", status]
//    - detail(id): ["orders", "detail", id]
//    (as const 로 리터럴 튜플을 유지하세요.)
//
// 3. createOrdersApi(client, fetcher)
//    - list(status): fetchQuery 로 { queryKey: orderKeys.list(status), queryFn: () => fetcher(status), staleTime: 30_000 }
//    - invalidate(): invalidateQueries({ queryKey: orderKeys.all })
//    - list 와 invalidate 의 반환 Promise 를 그대로 돌려줍니다.

import assert from "node:assert/strict";
import { QueryClient } from "@tanstack/query-core";
import { createStore, type StoreApi } from "zustand/vanilla";

export type CartItem = { sku: string; name: string; price: number; quantity: number };

export type CartState = {
  items: CartItem[];
  add: (item: Omit<CartItem, "quantity">) => void;
  remove: (sku: string) => void;
  setQuantity: (sku: string, quantity: number) => void;
  clear: () => void;
};

export function createCartStore(): StoreApi<CartState> {
  return createStore<CartState>()((set) => ({
    items: [],
    add: (item) =>
      set((state) => {
        const existing = state.items.find((row) => row.sku === item.sku);
        if (existing) {
          return {
            items: state.items.map((row) =>
              row.sku === item.sku ? { ...row, quantity: row.quantity + 1 } : row,
            ),
          };
        }
        return { items: [...state.items, { ...item, quantity: 1 }] };
      }),
    remove: (sku) => set((state) => ({ items: state.items.filter((row) => row.sku !== sku) })),
    setQuantity: (sku, quantity) =>
      set((state) =>
        quantity <= 0
          ? { items: state.items.filter((row) => row.sku !== sku) }
          : {
              items: state.items.map((row) =>
                row.sku === sku ? { ...row, quantity } : row,
              ),
            },
      ),
    clear: () => set({ items: [] }),
  }));
}

export const orderKeys = {
  all: ["orders"] as const,
  list: (status: string) => ["orders", "list", status] as const,
  detail: (id: string) => ["orders", "detail", id] as const,
};

export type Order = { id: string; amount: number };

export function createOrdersApi(client: QueryClient, fetcher: (status: string) => Promise<Order[]>) {
  return {
    list(status: string): Promise<Order[]> {
      return client.fetchQuery({
        queryKey: orderKeys.list(status),
        queryFn: () => fetcher(status),
        staleTime: 30_000,
      });
    },
    invalidate(): Promise<void> {
      return client.invalidateQueries({ queryKey: orderKeys.all });
    },
  };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const cart = createCartStore();
const selectTotal = (state: CartState): number =>
  state.items.reduce((sum, item) => sum + item.price * item.quantity, 0);

cart.getState().add({ sku: "KB-01", name: "키보드", price: 12000 });
cart.getState().add({ sku: "KB-01", name: "키보드", price: 12000 });
cart.getState().add({ sku: "MS-01", name: "마우스", price: 8000 });
assert.equal(cart.getState().items.length, 2, "서로 다른 sku 는 별도 행입니다");
assert.equal(cart.getState().items.find((item) => item.sku === "KB-01")?.quantity, 2, "같은 sku 는 수량이 증가합니다");
assert.equal(selectTotal(cart.getState()), 32000, "합계는 price * quantity 입니다");

cart.getState().setQuantity("KB-01", 5);
assert.equal(selectTotal(cart.getState()), 68000, "수량 변경이 합계에 반영됩니다");
cart.getState().setQuantity("MS-01", 0);
assert.equal(cart.getState().items.length, 1, "수량 0 은 삭제입니다");

const snapshots: number[] = [];
const unsubscribe = cart.subscribe((state) => snapshots.push(state.items.length));
cart.getState().clear();
assert.equal(cart.getState().items.length, 0, "clear 는 비웁니다");
assert.equal(snapshots.length, 1, "구독자는 상태 변경을 한 번 받습니다");
unsubscribe();

const client = new QueryClient();
let fetches = 0;
const fetcher = async (status: string): Promise<Order[]> => {
  fetches += 1;
  return [{ id: `A-${status}`, amount: 1000 }];
};
const api = createOrdersApi(client, fetcher);

const first = await api.list("paid");
const second = await api.list("paid");
assert.equal(first.length, 1, "목록을 반환해야 합니다");
assert.deepEqual(first, second, "같은 키는 같은 캐시를 사용합니다");
assert.equal(fetches, 1, "staleTime 안에서는 fetcher 가 한 번만 호출됩니다");

await api.invalidate();
await api.list("paid");
assert.equal(fetches, 2, "무효화 후에는 다시 가져와야 합니다");

assert.deepEqual(orderKeys.detail("A-1"), ["orders", "detail", "A-1"], "상세 키 모양이 맞아야 합니다");

console.log("✅ 모든 테스트 통과!");
