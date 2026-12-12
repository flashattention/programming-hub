// Zustand vanilla store: 클라이언트 상태와 셀렉터
import { createStore } from "zustand/vanilla";

type CartItem = { sku: string; name: string; price: number; quantity: number };

type CartState = {
  items: CartItem[];
  add: (item: Omit<CartItem, "quantity">) => void;
  remove: (sku: string) => void;
  clear: () => void;
};

// 1. 스토어는 상태와 액션을 함께 가집니다. 액션은 set 으로 새 상태를 만듭니다.
const cartStore = createStore<CartState>()((set) => ({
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
  clear: () => set({ items: [] }),
}));

// 2. 파생 값은 상태에 저장하지 않고 셀렉터로 계산합니다. 동기화 버그를 줄입니다.
const selectTotal = (state: CartState): number =>
  state.items.reduce((sum, item) => sum + item.price * item.quantity, 0);
const selectCount = (state: CartState): number =>
  state.items.reduce((sum, item) => sum + item.quantity, 0);

// 3. 구독은 변경 전후 상태를 받습니다. React 밖에서도 동작합니다.
const unsubscribe = cartStore.subscribe((state, previous) => {
  if (state.items !== previous.items) {
    console.log("장바구니 변경:", state.items.length, "종류, 합계", selectTotal(state));
  }
});

cartStore.getState().add({ sku: "KB-01", name: "키보드", price: 12000 });
cartStore.getState().add({ sku: "KB-01", name: "키보드", price: 12000 });
cartStore.getState().add({ sku: "MS-01", name: "마우스", price: 8000 });

console.log("합계:", selectTotal(cartStore.getState()), "| 수량:", selectCount(cartStore.getState()));

cartStore.getState().remove("MS-01");
console.log("삭제 후:", cartStore.getState().items.map((item) => item.sku));

unsubscribe();
cartStore.getState().clear();
console.log("clear 후 합계:", selectTotal(cartStore.getState()));

// 4. 스토어를 직접 변경하지 않고 액션으로만 바꾸는 것이 원칙입니다.
//    getState() 로 읽고, setState() 는 테스트·초기화 같은 특수한 경우에만 씁니다.
