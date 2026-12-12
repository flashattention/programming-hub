"""강의 콘텐츠를 실제 러너로 실행해 검증한다.

    uv run python scripts/check_content.py                      # 전체
    uv run python scripts/check_content.py python/07-concurrency # 경로에 문자열이 포함된 강의만
    uv run python scripts/check_content.py rag -v                # 실패 시 출력 전체 표시

규칙 (docs/AUTHORING.md 와 같다)
- lesson.md   : 프런트매터 필수 키(title, summary, duration, level, objectives)
- quiz.json   : [{q, options(4개), answer(0~3), explain}], 3문항 이상
- examples/*  : 실행 가능한 파일은 종료 코드 0. 단 `hub: expect-fail` 지시어가 있으면 0 이 아니어야 한다
- exercise.*  : (check.py 가 있으면 함께) 실행했을 때 **실패**해야 한다 — 채점이 미완성 상태를 잡아내는지 확인
- solution.*  : (check.py 가 있으면 함께) 실행했을 때 **통과**해야 한다
- exercise/ + solution/ + check.py (여러 파일 과제): 그대로는 check.py 실패, solution/ 을 exercise/ 에 덮으면 통과
"""

from __future__ import annotations

import asyncio
import os
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml  # noqa: E402

from app.runner import RUNNABLE, _directives, run_collect  # noqa: E402

ROOT = Path(__file__).resolve().parents[2] / "frontend" / "content" / "courses"
TEXT_EXT = re.compile(r"\.(py|ts|tsx|mts|js|mjs|rs|sh|sql|txt|json|jsonl|md|toml|yaml|yml|csv|tsv|html|xml|css|env|ini|cfg|lock|log)$|(^|/)(Dockerfile|Makefile|\.gitignore|\.env\.example)$")
SKIP = {"lesson.md", "quiz.json"}
LEVELS = {"입문", "초급", "중급", "고급", "전문가"}


def lesson_files(lesson: Path) -> dict[str, str]:
    out = {}
    for p in sorted(lesson.rglob("*")):
        rel = str(p.relative_to(lesson))
        if p.is_file() and rel not in SKIP and "__pycache__" not in rel and TEXT_EXT.search(rel):
            out[rel] = p.read_text(encoding="utf-8")
    return out


def check_meta(lesson: Path) -> list[tuple[str, bool, str]]:
    res = []
    text = (lesson / "lesson.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    try:
        meta = yaml.safe_load(m.group(1)) if m else None
    except yaml.YAMLError as e:
        meta = None
        res.append(("lesson.md", False, f"프런트매터 YAML 오류: {e}"))
    if not isinstance(meta, dict):
        res.append(("lesson.md", False, "프런트매터가 없습니다"))
    else:
        missing = [k for k in ("title", "summary", "duration", "level", "objectives") if not meta.get(k)]
        if missing:
            res.append(("lesson.md", False, f"프런트매터 누락: {missing}"))
        if meta.get("level") and meta["level"] not in LEVELS:
            res.append(("lesson.md", False, f"level 은 {sorted(LEVELS)} 중 하나"))
        body = text[m.end() :] if m else text
        if len(body) < 2500:
            res.append(("lesson.md", False, f"본문이 너무 짧습니다 ({len(body)}자)"))
    q = lesson / "quiz.json"
    if not q.exists():
        res.append(("quiz.json", False, "없음"))
    else:
        try:
            items = json.loads(q.read_text(encoding="utf-8"))
            assert isinstance(items, list) and len(items) >= 3, "3문항 이상이어야 합니다"
            for i, it in enumerate(items):
                assert isinstance(it.get("q"), str) and it["q"], f"Q{i + 1}: q 누락"
                assert isinstance(it.get("options"), list) and len(it["options"]) == 4, f"Q{i + 1}: options 는 4개"
                assert isinstance(it.get("answer"), int) and 0 <= it["answer"] < 4, f"Q{i + 1}: answer 는 0~3"
                assert it.get("explain"), f"Q{i + 1}: explain 누락"
        except (AssertionError, json.JSONDecodeError) as e:
            res.append(("quiz.json", False, str(e)))
    return res


async def run(files, entry, check, sem, timeout=90):
    async with sem:
        return await run_collect(files, entry, check=check, timeout=timeout)


def tail(res, verbose: bool) -> str:
    text = (res.error or res.stderr.strip() or res.stdout.strip()) if res.exit_code else res.stdout.strip()
    if verbose and res.exit_code:
        return "\n" + (res.stdout + "\n" + res.stderr + res.error).strip()
    return (text.splitlines() or [""])[-1][:200]


async def check_lesson(lesson: Path, sem: asyncio.Semaphore, verbose: bool) -> list[tuple[str, bool, str]]:
    name = str(lesson.relative_to(ROOT))
    results = [(f"{name}/{f}", ok, msg) for f, ok, msg in check_meta(lesson)]
    files = lesson_files(lesson)
    check = "check.py" if "check.py" in files else None
    jobs = []

    for rel in files:
        if rel.startswith("examples/") and rel.endswith(RUNNABLE) and "/" not in rel[len("examples/") :]:
            expect_fail = "expect-fail" in _directives(files[rel])
            if "no-run" in _directives(files[rel]):
                continue
            jobs.append((rel, files, rel, None, not expect_fail))
    exercise = next((f for f in files if re.fullmatch(r"exercise\.\w+", f) and f.endswith(RUNNABLE)), None)
    solution = next((f for f in files if re.fullmatch(r"solution\.\w+", f) and f.endswith(RUNNABLE)), None)
    if exercise:
        jobs.append((f"{exercise} (실패해야 함)", files, exercise, check, False))
        if not solution:
            results.append((f"{name}/solution", False, "exercise 는 있는데 solution 이 없습니다"))
    if solution:
        jobs.append((f"{solution} (통과해야 함)", files, solution, check, True))
    has_ex_dir = any(f.startswith("exercise/") for f in files)
    if has_ex_dir:
        if not check:
            results.append((f"{name}/check.py", False, "exercise/ 폴더 과제에는 check.py 가 필요합니다"))
        else:
            jobs.append(("exercise/ + check.py (실패해야 함)", files, "check.py", None, False))
            overlay = dict(files)
            n = 0
            for f, v in files.items():
                if f.startswith("solution/"):
                    overlay["exercise/" + f[len("solution/") :]] = v
                    n += 1
            if not n:
                results.append((f"{name}/solution/", False, "solution/ 폴더가 없습니다"))
            jobs.append(("solution/ → exercise/ + check.py (통과해야 함)", overlay, "check.py", None, True))
    elif check and not exercise:
        results.append((f"{name}/check.py", False, "check.py 는 있는데 exercise.* 나 exercise/ 가 없습니다"))

    outs = await asyncio.gather(*(run(f, e, c, sem) for _, f, e, c, _ in jobs))
    for (label, _, _, _, want_ok), res in zip(jobs, outs):
        passed = res.exit_code == 0 and not res.timed_out
        good = passed == want_ok and not (res.timed_out or res.error)
        msg = tail(res, verbose and not good)
        if not want_ok and passed:
            msg = "미완성 상태인데 채점을 통과합니다 — 채점 조건을 강화하세요"
        results.append((f"{name}/{label}", good, f"[{res.duration_ms}ms] {msg}"))
    return results


async def main(argv: list[str]) -> None:
    verbose = "-v" in argv
    filters = [a for a in argv if not a.startswith("-")]
    lessons = sorted({p.parent for p in ROOT.rglob("lesson.md")})
    if filters:
        lessons = [x for x in lessons if any(f in str(x.relative_to(ROOT)) + "/" for f in filters)]
    sem = asyncio.Semaphore(int(os.getenv("HUB_CHECK_JOBS", 2)))
    all_res = await asyncio.gather(*(check_lesson(x, sem, verbose) for x in lessons))
    fails = 0
    for res in all_res:
        for name, ok, msg in res:
            fails += not ok
            print(("✅" if ok else "❌"), name, "—", msg)
    print(f"\n{len(lessons)} lessons, {sum(len(r) for r in all_res)} checks, {fails} failures")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
