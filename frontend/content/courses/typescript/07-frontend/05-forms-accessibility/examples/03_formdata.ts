// 비제어 폼과 FormData 검증
import { z } from "zod";

const SignupSchema = z.object({
  email: z.email(),
  plan: z.enum(["free", "pro"]),
  terms: z.literal("on", { message: "약관에 동의해야 합니다" }),
  tags: z.array(z.string().min(1)).max(2),
});

// 1. FormData 는 문자열 또는 File 을 담습니다. 체크박스는 선택되지 않으면 null 입니다.
function formDataToObject(formData: FormData) {
  return {
    email: String(formData.get("email") ?? "").trim(),
    plan: String(formData.get("plan") ?? ""),
    terms: formData.get("terms") ?? undefined,
    tags: formData.getAll("tags").map(String),
  };
}

function parseSignup(formData: FormData) {
  const result = SignupSchema.safeParse(formDataToObject(formData));
  if (result.success) return { ok: true as const, data: result.data };
  return {
    ok: false as const,
    errors: result.error.issues.map((issue) => ({
      field: issue.path.join("."),
      message: issue.message,
    })),
  };
}

// 2. 유효한 제출
const valid = new FormData();
valid.set("email", " buyer@example.com ");
valid.set("plan", "pro");
valid.set("terms", "on");
valid.append("tags", "알림");
valid.append("tags", "마케팅");
console.log("유효:", parseSignup(valid));

// 3. 약관 미동의·잘못된 이메일·태그 초과
const invalid = new FormData();
invalid.set("email", "not-an-email");
invalid.set("plan", "enterprise");
for (const tag of ["a", "b", "c"]) invalid.append("tags", tag);
console.log("오류:", parseSignup(invalid));

// 4. Object.fromEntries 는 같은 키를 마지막 값으로 덮어씁니다. 다중 선택에는 getAll 을 쓰세요.
console.log("fromEntries:", Object.fromEntries(valid));
console.log("tags getAll:", valid.getAll("tags"));

// 5. 숫자 입력은 문자열로 옵니다. 폼 스키마에서 변환합니다.
const quantity = z.coerce.number().int().positive();
const fd = new FormData();
fd.set("quantity", "3");
console.log("수량:", quantity.parse(fd.get("quantity")));

// 6. 파일 입력은 File 로 들어옵니다. 크기·타입을 검증한 뒤 스트림으로 처리합니다.
const upload = new FormData();
upload.set("receipt", new File(["영수증"], "receipt.txt", { type: "text/plain" }));
const file = upload.get("receipt");
console.log("파일:", file instanceof File ? `${file.name} ${file.size}B ${file.type}` : "없음");

// 7. 비제어 폼은 DOM 이 값을 소유합니다. 서버 액션·네이티브 form 제출과 궁합이 좋지만,
//    입력에 따라 즉시 다른 UI 를 바꾸려면 제어 컴포넌트가 필요합니다.
