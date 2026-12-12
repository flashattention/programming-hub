// TanStack Query 코어: 캐시·staleTime·무효화
import { QueryClient } from "@tanstack/query-core";

type Order = { id: string; amount: number };

// 1. 쿼리 키는 배열입니다. 앞부분이 넓은 범위, 뒤로 갈수록 구체적입니다.
const orderKeys = {
  all: ["orders"] as const,
  list: (status: string) => [...orderKeys.all, "list", status] as const,
  detail: (id: string) => [...orderKeys.all, "detail", id] as const,
};

const client = new QueryClient();
let listCalls = 0;

async function loadOrders(status: string): Promise<Order[]> {
  listCalls += 1;
  return [
    { id: "A-1001", amount: 36000 },
    { id: "A-1002", amount: 12500 },
  ].filter(() => status === "all" || status === "paid");
}

// 2. staleTime 안에서는 캐시를 재사용합니다. queryFn 은 한 번만 호출됩니다.
const first = await client.fetchQuery({
  queryKey: orderKeys.list("paid"),
  queryFn: () => loadOrders("paid"),
  staleTime: 10_000,
});
const second = await client.fetchQuery({
  queryKey: orderKeys.list("paid"),
  queryFn: () => loadOrders("paid"),
  staleTime: 10_000,
});
console.log("첫 조회:", first.length, "| 두 번째 조회:", second.length, "| 실제 호출:", listCalls);

// 3. 무효화하면 다음 조회에서 다시 가져옵니다. 즉시 재조회는 refetchQueries 입니다.
await client.invalidateQueries({ queryKey: orderKeys.all });
await client.fetchQuery({
  queryKey: orderKeys.list("paid"),
  queryFn: () => loadOrders("paid"),
  staleTime: 10_000,
});
console.log("무효화 후 실제 호출:", listCalls);

// 4. 상세 캐시를 직접 갱신할 수 있습니다(낙관적 업데이트·서버 응답 반영).
client.setQueryData(orderKeys.detail("A-1001"), { id: "A-1001", amount: 40000 });
console.log("상세 캐시:", client.getQueryData<Order>(orderKeys.detail("A-1001")));

// 5. 캐시 스냅샷을 떠 두고 실패 시 되돌립니다.
const detailKey = orderKeys.detail("A-1002");
client.setQueryData<Order>(detailKey, { id: "A-1002", amount: 12500 });
const snapshot = client.getQueryData<Order>(detailKey);

client.setQueryData<Order>(detailKey, { id: "A-1002", amount: 99999 });   // 낙관적 변경
console.log("낙관적 값:", client.getQueryData<Order>(detailKey)?.amount);
client.setQueryData(detailKey, snapshot);                                   // 롤백
console.log("롤백 후:", client.getQueryData<Order>(detailKey)?.amount);

// 6. 캐시에서 제거하면 다음 조회는 네트워크를 다시 탑니다.
client.removeQueries({ queryKey: orderKeys.detail("A-1001") });
console.log("제거 후 상세 캐시:", client.getQueryData(detailKey));

client.clear();
console.log("전체 캐시 정리 완료");
