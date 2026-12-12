"""예제 3: OpenAPI 문서에서 경로·메서드·파라미터 읽기"""

spec = {
    "openapi": "3.1.0",
    "info": {"title": "한빛물류 주문 API", "version": "1.0.0"},
    "paths": {
        "/orders": {
            "get": {
                "summary": "주문 목록",
                "parameters": [
                    {"name": "status", "in": "query", "required": False, "schema": {"type": "string"}},
                    {"name": "cursor", "in": "query", "required": False, "schema": {"type": "string"}},
                    {"name": "limit", "in": "query", "required": False, "schema": {"type": "integer"}},
                ],
                "responses": {"200": {"description": "주문 목록"}, "429": {"description": "레이트 리밋"}},
            },
            "post": {
                "summary": "주문 생성",
                "parameters": [
                    {"name": "Idempotency-Key", "in": "header", "required": True, "schema": {"type": "string"}}
                ],
                "responses": {"201": {"description": "생성됨"}, "409": {"description": "중복"}},
            },
        },
        "/orders/{order_id}": {
            "get": {
                "summary": "주문 단건",
                "parameters": [
                    {"name": "order_id", "in": "path", "required": True, "schema": {"type": "string"}}
                ],
                "responses": {"200": {"description": "주문"}, "404": {"description": "없음"}},
            }
        },
    },
}


def operations(spec: dict):
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            yield path, method.upper(), operation


print("=== 오퍼레이션 ===")
for path, method, op in operations(spec):
    print(f"{method:6} {path:20} {op.get('summary', '')}")

print("\n=== 필수 파라미터 ===")
for path, method, op in operations(spec):
    required = [p["name"] for p in op.get("parameters", []) if p.get("required")]
    if required:
        print(f"{method} {path}: {required}")

print("\n=== 재시도 판단에 쓸 응답 코드 ===")
for path, method, op in operations(spec):
    codes = sorted(op.get("responses", {}))
    print(f"{method} {path}: {codes}")
