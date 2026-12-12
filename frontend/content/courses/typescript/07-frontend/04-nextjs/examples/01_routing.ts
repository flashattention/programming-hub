// Next.js App Router 파일 라우팅 매처 (순수 로직)
type RoutePattern = string;

type Match =
  | { pattern: RoutePattern; params: Record<string, string | string[] | undefined> }
  | undefined;

// 1. 패턴을 세그먼트로 나눕니다. [id], [...slug], [[...slug]] 를 지원합니다.
function matchRoute(pattern: RoutePattern, pathname: string): Match {
  const patternParts = pattern.split("/").filter(Boolean);
  const pathParts = pathname.split("/").filter(Boolean);
  const params: Record<string, string | string[] | undefined> = {};

  for (let index = 0; index < patternParts.length; index += 1) {
    const part = patternParts[index] as string;

    if (part.startsWith("[[...") && part.endsWith("]]")) {
      const name = part.slice(5, -2);
      const rest = pathParts.slice(index);
      params[name] = rest.length > 0 ? rest : undefined;
      return { pattern, params };
    }

    if (part.startsWith("[...") && part.endsWith("]")) {
      const name = part.slice(4, -1);
      const rest = pathParts.slice(index);
      if (rest.length === 0) return undefined;
      params[name] = rest;
      return { pattern, params };
    }

    const dynamic = part.match(/^\[(.+)\]$/);
    if (dynamic) {
      const value = pathParts[index];
      if (value === undefined) return undefined;
      params[dynamic[1] as string] = value;
      continue;
    }

    if (part !== pathParts[index]) return undefined;
  }

  return patternParts.length === pathParts.length ? { pattern, params } : undefined;
}

// 2. 구체적인 라우트가 먼저 매칭되도록 정렬합니다.
//    정적 > 동적 > catch-all > optional catch-all 순서입니다.
function score(pattern: string): number {
  const parts = pattern.split("/").filter(Boolean);
  return parts.reduce((sum, part) => {
    if (part.startsWith("[[...")) return sum + 1;
    if (part.startsWith("[...")) return sum + 2;
    if (part.startsWith("[")) return sum + 3;
    return sum + 4;
  }, 0);
}

const routes = [
  "/",
  "/orders",
  "/orders/[id]",
  "/orders/[id]/items/[sku]",
  "/docs/[...slug]",
  "/shop/[[...slug]]",
];

function resolve(pathname: string): Match {
  return [...routes]
    .sort((a, b) => score(b) - score(a))
    .map((pattern) => matchRoute(pattern, pathname))
    .find((match): match is Exclude<Match, undefined> => match !== undefined);
}

for (const path of ["/", "/orders", "/orders/A-1001", "/orders/A-1001/items/KB-01", "/docs/a/b", "/shop", "/shop/a/b", "/unknown"]) {
  const match = resolve(path);
  console.log(path, "→", match ? `${match.pattern} ${JSON.stringify(match.params)}` : "404");
}

// 3. generateStaticParams 는 동적 세그먼트의 값을 미리 만듭니다.
type Order = { id: string };
const orders: Order[] = [{ id: "A-1001" }, { id: "A-1002" }];

function generateStaticParams(): Array<{ id: string }> {
  return orders.map((order) => ({ id: order.id }));
}

const paths = generateStaticParams().map((params) => `/orders/${params.id}`);
console.log("정적 생성 경로:", paths);

// 4. searchParams 는 문자열 또는 문자열 배열입니다. 항상 정규화해서 씁니다.
function readParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}
console.log("searchParams 정규화:", readParam(["paid", "shipped"]), readParam("paid"), readParam(undefined));
