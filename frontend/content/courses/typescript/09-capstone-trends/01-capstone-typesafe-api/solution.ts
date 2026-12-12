// 실습: 재고 API 를 끝에서 끝까지 타입 안전하게 만들기
//
// 아래 두 가지를 완성하세요.
//
// 1. createProductApp(store)
//    - POST /products
//      · CreateProductSchema 로 JSON 검증, 실패 시 400 + VALIDATION_ERROR
//      · 같은 sku 가 이미 있으면 409 + CONFLICT
//      · 성공 시 201 + 생성된 Product
//    - GET /products/:id
//      · 있으면 200 + Product, 없으면 404 + NOT_FOUND
//    - GET /products?category=book|food|electronics
//      · category 가 있으면 해당 카테고리만, 없으면 전체
//      · 응답 형태는 { items: Product[] }
//
// 2. createProductClient(app)
//    - hc<ReturnType<typeof createProductApp>> 로 클라이언트를 만들고
//      fetch 에 app.request 를 주입해 네트워크 없이 동작하게 합니다.
//
// ProductStore 는 이미 구현되어 있습니다. 라우트와 클라이언트에 집중하세요.

import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";
import { hc } from "hono/client";
import assert from "node:assert/strict";

export const Category = z.enum(["book", "food", "electronics"]);

export const ProductSchema = z.object({
  id: z.string(),
  sku: z.string().min(1),
  name: z.string().min(1),
  price: z.number().int().positive(),
  category: Category,
  stock: z.number().int().min(0),
});

export const CreateProductSchema = ProductSchema.pick({
  sku: true,
  name: true,
  price: true,
  category: true,
  stock: true,
}).strict();

export type Product = z.infer<typeof ProductSchema>;
export type CreateProductInput = z.infer<typeof CreateProductSchema>;
export type ErrorBody = { error: { code: string; message: string; details?: string[] } };

export function errorBody(code: string, message: string, details?: string[]): ErrorBody {
  return { error: { code, message, ...(details ? { details } : {}) } };
}

export class ProductStore {
  private products = new Map<string, Product>();
  private sequence = 0;

  create(input: CreateProductInput): Product {
    this.sequence += 1;
    const product: Product = { id: `prod_${this.sequence}`, ...input };
    this.products.set(product.id, product);
    return product;
  }

  get(id: string): Product | undefined {
    return this.products.get(id);
  }

  findBySku(sku: string): Product | undefined {
    return [...this.products.values()].find((product) => product.sku === sku);
  }

  list(category?: Product["category"]): Product[] {
    return [...this.products.values()].filter((product) => !category || product.category === category);
  }
}

export function createProductApp(store = new ProductStore()) {
  return new Hono()
    .post(
      "/products",
      zValidator("json", CreateProductSchema, (result, c) => {
        if (!result.success) {
          const details = result.error.issues.map((issue) => `${issue.path.join(".")}: ${issue.message}`);
          return c.json(errorBody("VALIDATION_ERROR", "입력이 올바르지 않습니다", details), 400);
        }
      }),
      (c) => {
        const input = c.req.valid("json");
        if (store.findBySku(input.sku)) {
          return c.json(errorBody("CONFLICT", "이미 존재하는 SKU 입니다"), 409);
        }
        return c.json(store.create(input), 201);
      },
    )
    .get(
      "/products",
      zValidator("query", z.object({ category: Category.optional() }), (result, c) => {
        if (!result.success) return c.json(errorBody("VALIDATION_ERROR", "category 값이 올바르지 않습니다"), 400);
      }),
      (c) => c.json({ items: store.list(c.req.valid("query").category) }),
    )
    .get("/products/:id", (c) => {
      const product = store.get(c.req.param("id"));
      if (!product) return c.json(errorBody("NOT_FOUND", "상품을 찾을 수 없습니다"), 404);
      return c.json(product);
    });
}

export function createProductClient(app: ReturnType<typeof createProductApp>) {
  return hc<ReturnType<typeof createProductApp>>("http://localhost", { fetch: app.request });
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const store = new ProductStore();
const app = createProductApp(store);

const created = await app.request("/products", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "BK-001", name: "TypeScript 책", price: 32000, category: "book", stock: 5 }),
});
const createdBody = (await created.json()) as Product | ErrorBody;
console.log("생성:", created.status, createdBody);
assert.equal(created.status, 201);
if (!("id" in createdBody)) throw new Error("생성 응답에 id 가 없습니다");

const duplicate = await app.request("/products", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "BK-001", name: "중복", price: 1000, category: "book", stock: 1 }),
});
assert.equal(duplicate.status, 409, "같은 sku 는 409 로 거부해야 합니다");
assert.equal(((await duplicate.json()) as ErrorBody).error.code, "CONFLICT");

const invalid = await app.request("/products", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "FD-001", name: "간식", price: -1, category: "food", stock: 1 }),
});
assert.equal(invalid.status, 400, "가격이 음수면 400 이어야 합니다");
assert.equal(((await invalid.json()) as ErrorBody).error.code, "VALIDATION_ERROR");

const fetched = await app.request(`/products/${createdBody.id}`);
assert.equal(fetched.status, 200);
assert.equal(((await fetched.json()) as Product).sku, "BK-001");

const missing = await app.request("/products/prod_999");
assert.equal(missing.status, 404);
assert.equal(((await missing.json()) as ErrorBody).error.code, "NOT_FOUND");

await app.request("/products", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ sku: "EL-001", name: "케이블", price: 9000, category: "electronics", stock: 2 }),
});
const books = await app.request("/products?category=book");
const booksBody = (await books.json()) as { items: Product[] };
assert.equal(booksBody.items.length, 1, "book 카테고리만 필터링해야 합니다");

const client = createProductClient(app);
const viaClient = await client.products.$post({
  json: { sku: "FD-002", name: "커피", price: 4500, category: "food", stock: 10 },
});
assert.equal(viaClient.status, 201);
const clientProduct = (await viaClient.json()) as Product;
const clientGet = await client.products[":id"].$get({ param: { id: clientProduct.id } });
assert.equal(clientGet.status, 200);

// @ts-expect-error stock 이 빠진 요청은 타입 오류입니다
await client.products.$post({ json: { sku: "FD-003", name: "차", price: 3000, category: "food" } });

console.log("✅ 모든 테스트 통과!");
