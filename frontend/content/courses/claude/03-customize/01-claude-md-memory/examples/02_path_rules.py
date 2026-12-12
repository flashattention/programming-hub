"""`.claude/rules/*.md` 의 `paths` 패턴이 어떤 파일에 일치하는지 확인합니다.

공식 문서(memory#path-specific-rules)의 패턴 표를 그대로 재현합니다.
- `**/*.ts`             : 기준 디렉터리 아래 어디든 .ts
- `src/**/*`            : src/ 아래 전부
- `*.md`                : 어디든 .md (슬래시 없는 패턴은 모든 깊이 — gitignore 방식)
- `/*.md`               : 기준 디렉터리 바로 아래의 .md 만
- `src/components/*.tsx`: 그 폴더 바로 아래만 (하위 폴더 제외)
- `{ts,tsx}`            : 중괄호 확장
"""

import re


def expand_braces(pattern: str) -> list[str]:
    m = re.search(r"\{([^{}]*)\}", pattern)
    if not m:
        return [pattern]
    out = []
    for alt in m.group(1).split(","):
        out += expand_braces(pattern[: m.start()] + alt + pattern[m.end() :])
    return out


def glob_to_regex(pattern: str) -> re.Pattern:
    if pattern.startswith("/"):
        pattern = pattern[1:]  # 기준 디렉터리에 고정
    elif "/" not in pattern:
        pattern = "**/" + pattern  # 슬래시가 없으면 모든 깊이
    rx, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            rx += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            rx += ".*"
            i += 2
        elif pattern[i] == "*":
            rx += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            rx += "[^/]"
            i += 1
        else:
            rx += re.escape(pattern[i])
            i += 1
    return re.compile(rx + r"\Z")


def matches(patterns: list[str], path: str) -> bool:
    return any(glob_to_regex(p).match(path) for pat in patterns for p in expand_braces(pat))


files = [
    "README.md",
    "docs/guide.md",
    "src/api/orders/handler.ts",
    "src/components/Button.tsx",
    "src/components/forms/Input.tsx",
    "src/web/App.tsx",
    "scripts/seed.ts",
]
rules = {
    "**/*.ts": ["**/*.ts"],
    "src/**/*": ["src/**/*"],
    "*.md": ["*.md"],
    "/*.md": ["/*.md"],
    "src/components/*.tsx": ["src/components/*.tsx"],
    "src/api/**/*.{ts,tsx}": ["src/api/**/*.{ts,tsx}"],
}

width = max(len(f) for f in files)
print("파일".ljust(width), *[name.ljust(len(name)) for name in rules], sep=" | ")
for f in files:
    cells = [("O" if matches(pats, f) else ".").center(len(name)) for name, pats in rules.items()]
    print(f.ljust(width), *cells, sep=" | ")

print("\n관찰 포인트")
print("- '*.md' 는 docs/guide.md 에도 일치하지만 '/*.md' 는 README.md 에만 일치합니다.")
print("- 'src/components/*.tsx' 는 forms/ 하위 폴더의 Input.tsx 를 잡지 않습니다.")
print("- API 규칙은 src/api 아래의 .ts 를 다룰 때만 로드되어, 웹 작업의 컨텍스트를 차지하지 않습니다.")

# 학습자가 고친 결과를 스스로 확인할 수 있도록 간단한 단정문
assert matches(["/*.md"], "README.md") and not matches(["/*.md"], "docs/guide.md")
assert matches(["*.md"], "docs/guide.md")
assert not matches(["src/components/*.tsx"], "src/components/forms/Input.tsx")
