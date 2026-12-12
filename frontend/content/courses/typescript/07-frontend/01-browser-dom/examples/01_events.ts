// 브라우저 이벤트 모델: 리스너 옵션, once, AbortSignal, 전파
// Node 에도 EventTarget·Event·CustomEvent 가 전역으로 있어 브라우저와 같은 방식으로 실습할 수 있습니다.

// 1. 기본 리스너와 once
const button = new EventTarget();
let clicks = 0;
button.addEventListener("click", () => {
  clicks += 1;
});
button.addEventListener("click", () => {
  console.log("한 번만 실행되는 리스너");
}, { once: true });

button.dispatchEvent(new Event("click"));
button.dispatchEvent(new Event("click"));
console.log("클릭 횟수:", clicks);

// 2. CustomEvent 로 데이터를 전달합니다. detail 은 구조적 복제 가능한 값이어야 합니다.
button.addEventListener("order:selected", (event) => {
  const detail = (event as CustomEvent<{ orderId: string; amount: number }>).detail;
  console.log("선택된 주문:", detail.orderId, detail.amount);
});
button.dispatchEvent(new CustomEvent("order:selected", { detail: { orderId: "A-1001", amount: 36000 } }));

// 3. AbortSignal 로 리스너를 한 번에 정리합니다. React effect·컴포넌트 언마운트에 유용합니다.
const controller = new AbortController();
const inbox = new EventTarget();
inbox.addEventListener("message", () => console.log("수신 1"), { signal: controller.signal });
inbox.addEventListener("message", () => console.log("수신 2"), { signal: controller.signal });
inbox.dispatchEvent(new Event("message"));
controller.abort();
inbox.dispatchEvent(new Event("message"));
console.log("abort 후 리스너 정리 완료");

// 4. 브라우저 이벤트는 capture → target → bubble 순서로 전파됩니다.
//    Node 의 EventTarget 은 버블링이 없으므로, DOM 트리를 순수 함수로 모델링해 확인합니다.
type DomNode = { id: string; parent: DomNode | null; attrs: Record<string, string> };

function pathToRoot(node: DomNode): DomNode[] {
  const path: DomNode[] = [];
  let current: DomNode | null = node;
  while (current) {
    path.push(current);
    current = current.parent;
  }
  return path;
}

const root: DomNode = { id: "root", parent: null, attrs: {} };
const list: DomNode = { id: "list", parent: root, attrs: {} };
const item: DomNode = { id: "item-1", parent: list, attrs: { "data-action": "open", "data-id": "A-1001" } };
const label: DomNode = { id: "label", parent: item, attrs: {} };

const path = pathToRoot(label);
console.log("버블 경로:", path.map((node) => node.id).join(" → "));
console.log("캡처 경로:", [...path].reverse().map((node) => node.id).join(" → "));

// 5. 이벤트 위임: 실제 대상에서 위로 올라가며 data-action 을 찾습니다.
function closestAction(node: DomNode): { node: DomNode; action: string } | undefined {
  let current: DomNode | null = node;
  while (current) {
    const action = current.attrs["data-action"];
    if (action) return { node: current, action };
    current = current.parent;
  }
  return undefined;
}

console.log("위임 결과:", closestAction(label));
console.log("일치 없음:", closestAction(root));
