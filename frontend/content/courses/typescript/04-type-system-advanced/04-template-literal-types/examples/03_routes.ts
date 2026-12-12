// 라우트 문자열에서 매개변수 이름을 추출하고, 경로를 타입 안전하게 만들기
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Split<S extends string, D extends string> = S extends `${infer Head}${D}${infer Tail}`
  ? [Head, ...Split<Tail, D>]
  : [S];

type RouteParams<S extends string> = {
  [Part in Split<S, "/">[number] as Part extends `:${infer Name}` ? Name : never]: string;
};

type _t1 = Expect<Equal<Split<"orders/A-1/items", "/">, ["orders", "A-1", "items"]>>;
type _t2 = Expect<Equal<Split<"orders", "/">, ["orders"]>>;
type _t3 = Expect<
  Equal<RouteParams<"/orders/:orderId/items/:itemId">, { orderId: string; itemId: string }>
>;
type _t4 = Expect<Equal<RouteParams<"/orders">, {}>>;

function buildPath<const S extends string>(template: S, params: RouteParams<S>): string {
  return template.replace(/:([A-Za-z][A-Za-z0-9]*)/g, (_, name: string) => {
    const value = (params as Record<string, string>)[name];
    if (value === undefined) throw new Error(`경로 매개변수 누락: ${name}`);
    return value;
  });
}

const orderPath = buildPath("/orders/:orderId/items/:itemId", { orderId: "A-1001", itemId: "I-2" });
console.log("주문 경로:", orderPath);

const customerPath = buildPath("/customers/:customerId", { customerId: "C-01" });
console.log("고객 경로:", customerPath);

const callWithMissingParam = () => {
  // @ts-expect-error — itemId 가 빠졌습니다
  buildPath("/orders/:orderId/items/:itemId", { orderId: "A-1001" });
};
const callWithExtraParam = () => {
  // @ts-expect-error — template 에 없는 매개변수입니다
  buildPath("/orders/:orderId", { orderId: "A-1001", itemId: "I-2" });
};
void callWithMissingParam;
void callWithExtraParam;

// 경로를 실제 문자열에서 파싱해 매개변수 객체로 돌려줍니다.
function parsePath<const S extends string>(template: S, path: string): RouteParams<S> {
  const templateParts = template.split("/");
  const pathParts = path.split("/");
  const values: Record<string, string> = {};
  templateParts.forEach((part, index) => {
    if (part.startsWith(":")) values[part.slice(1)] = pathParts[index] ?? "";
  });
  return values as RouteParams<S>;
}

const parsed = parsePath("/orders/:orderId/items/:itemId", "/orders/A-1001/items/I-2");
console.log("파싱 결과:", parsed);
console.log("주문 번호:", parsed.orderId, "항목:", parsed.itemId);

// 쿼리 문자열의 키를 타입으로 표현합니다.
type QueryKey = `filter.${string}` | `sort.${string}`;
const query: Record<QueryKey, string> = {
  "filter.status": "paid",
  "sort.amount": "desc",
};
console.log("쿼리:", query);

// 템플릿 리터럴은 재귀와 만나면 문자열을 분해하는 파서가 됩니다.
type ReplaceAll<S extends string, From extends string, To extends string> = From extends ""
  ? S
  : S extends `${infer Head}${From}${infer Tail}`
    ? `${Head}${To}${ReplaceAll<Tail, From, To>}`
    : S;

type Slashed = ReplaceAll<"orders.A-1.items", ".", "/">;
const slashed: Slashed = "orders/A-1/items";
console.log("치환 결과:", slashed);
