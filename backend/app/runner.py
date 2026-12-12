"""격리된 subprocess 에서 사용자 코드를 실행한다 (Python · TypeScript/JavaScript · Rust · bash · SQL).

AgentLab 의 runner 를 여러 언어로 일반화한 것이다. 방어선:
- 실행마다 새 작업 디렉터리, 최소 환경변수(서버 비밀값 전달 안 함)
- 네트워크 네임스페이스 격리(`unshare -rn`, 가능할 때): 루프백만 남고 외부 연결은 전부 끊긴다.
  LLM 호출은 키 주입 프록시(유닉스 소켓)로만 나간다 (keyproxy.py, sandbox/launch.py)
- 프로세스 그룹 단위 타임아웃 kill, 출력량 상한, rlimit(CPU·파일 크기·프로세스 수, Python 은 메모리까지)
- 전역 동시 실행 수 제한(세마포어)
컨테이너 수준 격리(non-root, 메모리 cgroup)는 Dockerfile·배포 환경이 담당한다.

실행 단위는 "스텝"이다. 엔트리 파일의 확장자로 스텝을 정한다.
  .py            → python entry            (test_*.py 는 pytest)
  .ts .tsx .mts  → tsc --noEmit (타입 검사) → tsx entry   (*.test.ts 는 node --test)
  .js .mjs       → node entry
  .rs            → rustc (사전 빌드된 크레이트 링크) → 실행   (#[test] 가 있으면 테스트도 실행)
  .sh            → bash entry
  .sql           → hublab.sqlrun (setup.sql 적용 후 문장별 실행)
check 가 주어지면 엔트리 스텝이 성공한 뒤 `python <check>` 를 실행한다 (자동 채점).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path

from .keyproxy import proxied_keys

BACKEND = Path(__file__).resolve().parent.parent
SANDBOX = BACKEND / "sandbox"
DATA = Path(os.getenv("HUB_DATA_DIR", BACKEND / "data"))
WORK_ROOT = Path(os.getenv("HUB_WORK_ROOT", DATA / "runs"))
NODE_DIR = SANDBOX / "node"
RUST_DIR = Path(os.getenv("HUB_RUST_DIR", DATA / "rust"))  # scripts/setup_rust.py 가 만든다 (externs.json, deps/)
LAUNCH = SANDBOX / "launch.py"

MAX_OUTPUT = int(os.getenv("HUB_MAX_OUTPUT", 200_000))
MAX_TIMEOUT = int(os.getenv("HUB_MAX_TIMEOUT", 120))
MAX_CONCURRENCY = int(os.getenv("HUB_MAX_CONCURRENCY", 6))
NPROC_LIMIT = int(os.getenv("HUB_NPROC_LIMIT", 0))  # 0 = 적용 안 함 (개발 PC). 컨테이너에서는 512 권장
MEM_LIMIT_MB = int(os.getenv("HUB_MEM_LIMIT_MB", 6144))  # Python 스텝의 가상 주소 공간 상한
MAX_FILES = 256
MAX_FILE_BYTES = 300_000
MAX_TOTAL_BYTES = 3_000_000

_semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

RUNNABLE = (".py", ".ts", ".tsx", ".mts", ".js", ".mjs", ".rs", ".sh", ".sql")


class RunError(ValueError):
    pass


def _detect_netns() -> bool:
    if os.getenv("HUB_NETNS", "auto") == "off" or not shutil.which("unshare"):
        return False
    try:
        return subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


NETNS = _detect_netns()


def _find(*names: str) -> str | None:
    for n in names:
        p = shutil.which(n) or shutil.which(n, path=str(Path.home() / ".cargo" / "bin"))
        if p:
            return p
    return None


def _free_threaded_python() -> str | None:
    hit = os.getenv("HUB_PYTHON_FT")
    if hit:
        return hit
    try:
        out = subprocess.run(["uv", "python", "find", "3.14t"], capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or None if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


PY_FT = _free_threaded_python()
RUSTC = _find("rustc")


def toolchains() -> dict:
    return {
        "python": sys.version.split()[0],
        "python_free_threaded": bool(PY_FT),
        "node": bool(shutil.which("node")) and (NODE_DIR / "node_modules").exists(),
        "rust": bool(RUSTC) and (RUST_DIR / "externs.json").exists(),
        "netns": NETNS,
    }


def check_files(files: dict[str, str], entry: str | None = None) -> None:
    if len(files) > MAX_FILES:
        raise RunError(f"파일이 너무 많습니다 ({len(files)}개, 최대 {MAX_FILES}개).")
    total = 0
    for rel, content in files.items():
        if not isinstance(content, str):
            raise RunError(f"파일 내용이 문자열이 아닙니다: {rel}")
        size = len(content.encode())
        if size > MAX_FILE_BYTES:
            raise RunError(f"파일 하나가 너무 큽니다: {rel} ({MAX_FILE_BYTES // 1000}KB 제한).")
        total += size
        if len(rel) > 300 or "\x00" in rel:
            raise RunError(f"잘못된 파일 경로: {rel[:60]}")
    if total > MAX_TOTAL_BYTES:
        raise RunError(f"파일 전체 크기가 너무 큽니다 ({total // 1000}KB).")
    if entry is not None and entry not in files:
        raise RunError(f"엔트리 파일 {entry} 이(가) 없습니다.")


def _safe_path(root: Path, rel: str) -> Path:
    rel = rel.replace("\\", "/").lstrip("/")
    p = (root / rel).resolve()
    if root not in p.parents and p != root:
        raise RunError(f"잘못된 파일 경로: {rel}")
    return p


def _directives(src: str) -> set[str]:
    """파일 앞부분의 `# hub: a, b` / `// hub: a` / `-- hub: a` 지시어."""
    out: set[str] = set()
    for line in src.splitlines()[:12]:
        m = re.match(r"\s*(?:#|//|--)\s*hub:\s*(.+)", line)
        if m:
            out |= {d.strip() for d in m.group(1).split(",") if d.strip()}
    return out


@dataclass
class Step:
    label: str
    cmd: list[str]
    kind: str = "run"  # compile | run | check
    mem_limit: bool = False
    env: dict[str, str] = field(default_factory=dict)
    quiet_ok: bool = False  # 성공하면 출력을 보여 주지 않는다 (타입 검사·컴파일)


DEFAULT_TSCONFIG = {
    "compilerOptions": {
        "target": "ESNext",
        "lib": ["ESNext", "DOM", "DOM.Iterable"],
        "module": "preserve",
        "moduleResolution": "bundler",
        "strict": True,
        "noEmit": True,
        "skipLibCheck": True,
        "jsx": "react-jsx",
        "allowImportingTsExtensions": True,
        "resolveJsonModule": True,
        "noFallthroughCasesInSwitch": True,
        "types": ["node"],
    }
}


def _plan(workdir: Path, files: dict[str, str], entry: str, check: str | None) -> list[Step]:
    ext = Path(entry).suffix
    src = files[entry]
    flags = _directives(src)
    steps: list[Step] = []
    py = sys.executable

    if ext == ".py":
        exe = py
        if "free-threaded" in flags:
            if not PY_FT:
                raise RunError("이 서버에는 free-threaded 파이썬(3.14t)이 설치되어 있지 않습니다.")
            exe = PY_FT
        name = Path(entry).name
        if name.startswith("test_") or name.endswith("_test.py") or "pytest" in flags:
            steps.append(Step(f"pytest {entry}", [py, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", entry], mem_limit=True))
        else:
            extra = ["-X", "gil=0"] if exe == PY_FT else []
            steps.append(Step(f"python {entry}", [exe, "-X", "utf8", *extra, entry], mem_limit=True))
    elif ext in (".ts", ".tsx", ".mts", ".js", ".mjs"):
        if not (NODE_DIR / "node_modules").exists():
            raise RunError("이 서버에는 Node 샌드박스 패키지가 설치되어 있지 않습니다 (backend/sandbox/node 에서 npm install).")
        nm = workdir / "node_modules"
        if not nm.exists():
            nm.symlink_to(NODE_DIR / "node_modules")
        if "package.json" not in files:
            (workdir / "package.json").write_text('{"type":"module","private":true}\n')
        bin_ = NODE_DIR / "node_modules" / ".bin"
        node_env = {"NODE_OPTIONS": "--max-old-space-size=768", "NODE_NO_WARNINGS": "1"}
        is_ts = ext != ".js" and ext != ".mjs"
        if is_ts and "no-typecheck" not in flags:
            if "tsconfig.json" in files:
                tsc = [str(bin_ / "tsc"), "--noEmit", "--pretty", "false", "-p", "tsconfig.json"]
            else:
                cfg = dict(DEFAULT_TSCONFIG, files=[entry])
                (workdir / "tsconfig.json").write_text(json.dumps(cfg))
                tsc = [str(bin_ / "tsc"), "--pretty", "false", "-p", "tsconfig.json"]
            steps.append(Step(f"tsc --noEmit {entry}", tsc, kind="compile", env=node_env, quiet_ok=True))
        if "typecheck-only" not in flags:
            name = Path(entry).name
            if re.search(r"\.test\.(ts|tsx|mts|js|mjs)$", name):
                steps.append(Step(f"node --test {entry}", ["node", "--import", "tsx", "--test", entry], env=node_env))
            elif is_ts:
                steps.append(Step(f"tsx {entry}", [str(bin_ / "tsx"), entry], env=node_env))
            else:
                steps.append(Step(f"node {entry}", ["node", entry], env=node_env))
    elif ext == ".rs":
        externs_file = RUST_DIR / "externs.json"
        if not RUSTC or not externs_file.exists():
            raise RunError("이 서버에는 Rust 툴체인이 준비되어 있지 않습니다 (rustup 설치 후 backend/scripts/setup_rust.py 실행).")
        info = json.loads(externs_file.read_text())
        base = [RUSTC, "--edition", info.get("edition", "2024"), "-L", f"dependency={info['deps_dir']}", "--color", "never"]
        for name, path in info["externs"].items():
            base += ["--extern", f"{name}={path}"]
        opt = ["-C", "opt-level=3"] if "release" in flags else ["-C", "debuginfo=0"]
        if "allow-warnings" not in flags:
            base += ["-A", "dead_code", "-A", "unused_crate_dependencies"]
        out = workdir / ".hub" / "bin"
        out.mkdir(parents=True, exist_ok=True)
        rust_env = {"RUSTUP_HOME": os.getenv("RUSTUP_HOME", str(Path.home() / ".rustup")), "CARGO_HOME": os.getenv("CARGO_HOME", str(Path.home() / ".cargo"))}
        all_src = "\n".join(v for k, v in files.items() if k.endswith(".rs") and Path(k).parent == Path(entry).parent)
        code_only = re.sub(r"//[^\n]*", "", src)
        has_main = re.search(r"(?:^|[\s\]])(?:pub\s+)?(?:async\s+)?fn\s+main\s*\(", code_only, re.M) is not None
        has_tests = "#[test]" in all_src or "#[tokio::test]" in all_src
        if has_main:
            steps.append(Step(f"rustc {entry}", [*base, *opt, entry, "-o", str(out / "main")], kind="compile", env=rust_env, quiet_ok="show-warnings" not in flags))
            steps.append(Step("./main", [str(out / "main")], env={"RUST_BACKTRACE": "0"}))
        if has_tests or not has_main:
            crate_type = [] if has_main else ["--crate-type", "lib"]
            steps.append(Step(f"rustc --test {entry}", [*base, *opt, *crate_type, "--test", entry, "-o", str(out / "tests")], kind="compile", env=rust_env, quiet_ok=True))
            steps.append(Step("cargo test", [str(out / "tests"), "--color", "never"], env={"RUST_BACKTRACE": "0"}))
    elif ext == ".sh":
        steps.append(Step(f"bash {entry}", ["bash", entry]))
    elif ext == ".sql":
        steps.append(Step(f"sql {entry}", [py, "-X", "utf8", "-m", "hublab.sqlrun", entry], mem_limit=True))
    elif not check:
        raise RunError(f"{entry} 은(는) 실행할 수 있는 파일이 아닙니다.")

    if check:
        if check not in files:
            raise RunError(f"채점 스크립트 {check} 이(가) 없습니다.")
        steps.append(Step("채점", [py, "-X", "utf8", check], kind="check", mem_limit=True))
    return steps


def _preexec(timeout: int, mem_limit: bool):
    def fn():  # pragma: no cover - 자식 프로세스에서 실행
        os.setsid()
        if sys.platform.startswith("linux"):
            import resource

            resource.setrlimit(resource.RLIMIT_CPU, (timeout * 4 + 5, timeout * 4 + 5))  # 멀티코어 병렬 예제를 위해 넉넉히
            if mem_limit and MEM_LIMIT_MB > 0:
                mem = MEM_LIMIT_MB * 1024 * 1024
                resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
            resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            if NPROC_LIMIT > 0:
                resource.setrlimit(resource.RLIMIT_NPROC, (NPROC_LIMIT, NPROC_LIMIT))

    return fn


def _base_env(workdir: Path, mock: bool) -> dict[str, str]:
    path = [os.path.dirname(sys.executable), str(SANDBOX / "bin"), str(NODE_DIR / "node_modules" / ".bin")]
    node = shutil.which("node")
    if node:
        path.append(os.path.dirname(node))
    path += ["/usr/local/bin", "/usr/bin", "/bin"]
    env = {
        "PATH": ":".join(dict.fromkeys(path)),
        "HOME": str(workdir),
        "TMPDIR": str(workdir / ".hub" / "tmp"),
        "PYTHONPATH": f"{SANDBOX / 'python'}:{workdir}",
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "dumb",
        "NO_COLOR": "1",
        "HUB_SANDBOX": "1",
        "HUB_MODEL_DIR": str(DATA / "models"),
        "TIKTOKEN_CACHE_DIR": str(DATA / "tiktoken"),
        "HF_HUB_OFFLINE": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "GIT_CONFIG_GLOBAL": str(SANDBOX / "gitconfig"),
        "GIT_TERMINAL_PROMPT": "0",
        "OMP_NUM_THREADS": "2",
        "ANONYMIZED_TELEMETRY": "False",
    }
    if mock:
        env["HUB_MOCK"] = "1"
    return env


async def stream_run(
    files: dict[str, str],
    entry: str,
    *,
    check: str | None = None,
    api_keys: dict[str, str] | None = None,
    model: str | None = None,
    timeout: int = 30,
    stdin: str | None = None,
) -> AsyncIterator[dict]:
    """실행 이벤트를 순서대로 yield 한다: start → (step | stdout | stderr)* → exit."""
    check_files(files, entry)
    timeout = max(1, min(int(timeout), MAX_TIMEOUT))
    api_keys = {k: v for k, v in (api_keys or {}).items() if v}
    mock = not api_keys

    async with _semaphore, proxied_keys(api_keys) as proxy_env:
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        workdir = Path(tempfile.mkdtemp(prefix="hub-", dir=WORK_ROOT)).resolve()
        started = time.perf_counter()
        code = 1
        timed_out = False
        try:
            for rel, content in files.items():
                p = _safe_path(workdir, rel)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                if rel.endswith(".sh"):
                    p.chmod(0o755)
            (workdir / ".hub" / "tmp").mkdir(parents=True, exist_ok=True)
            steps = _plan(workdir, files, entry, check)
            env = _base_env(workdir, mock)
            if any("langchain" in v or "langgraph" in v for v in files.values()):
                env["HUB_AGENT"] = "1"
            if model:
                env["HUB_MODEL"] = model
            env.update(proxy_env)
            yield {"type": "start", "mock": mock, "entry": entry, "steps": [s.label for s in steps]}
            budget = {"left": MAX_OUTPUT}
            deadline = started + timeout
            stdout_log = (workdir / ".hub" / "stdout.txt").open("a", encoding="utf-8")
            try:
                for i, step in enumerate(steps):
                    yield {"type": "step", "index": i, "label": step.label, "kind": step.kind}
                    held: list[dict] = []
                    code = None  # type: ignore[assignment]
                    async for ev in _exec(step, workdir, env, deadline, budget, stdin if step.kind == "run" else None):
                        if ev["type"] == "_exit":
                            code, timed_out = ev["code"], ev["timed_out"]
                        elif step.quiet_ok:
                            held.append(ev)
                        else:
                            if ev["type"] == "stdout" and step.kind == "run":
                                stdout_log.write(ev["data"])
                                stdout_log.flush()
                            yield ev
                    if step.quiet_ok and code != 0:
                        for ev in held:
                            yield ev
                    if timed_out:
                        yield {"type": "stderr", "data": f"\n[Hub] 실행 시간 {timeout}초를 초과하여 중단했습니다.\n"}
                    if code != 0:
                        break
            finally:
                stdout_log.close()
            yield {
                "type": "exit",
                "code": code,
                "timed_out": timed_out,
                "duration_ms": int((time.perf_counter() - started) * 1000),
                "mock": mock,
                "graded": bool(check),
            }
        finally:
            shutil.rmtree(workdir, ignore_errors=True)


async def _exec(step: Step, workdir: Path, env: dict, deadline: float, budget: dict, stdin: str | None) -> AsyncIterator[dict]:
    launcher = [sys.executable, "-I", "-S", str(LAUNCH), "--"]
    cmd = (["unshare", "-rn", "--"] if NETNS else []) + launcher + step.cmd
    remaining = max(1, int(deadline - time.perf_counter()))
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(workdir),
        env={**env, **step.env},
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        preexec_fn=_preexec(remaining, step.mem_limit),
    )
    if stdin:
        proc.stdin.write(stdin.encode())  # type: ignore[union-attr]
    proc.stdin.close()  # type: ignore[union-attr]

    queue: asyncio.Queue[dict | None] = asyncio.Queue()
    prefix = str(workdir) + "/"

    async def pump(stream: asyncio.StreamReader, kind: str):
        while True:
            chunk = await stream.read(4096)
            if not chunk:
                break
            if budget["left"] <= 0:
                continue
            text = chunk.decode("utf-8", errors="replace").replace(prefix, "")
            text = text[: budget["left"]]
            budget["left"] -= len(text)
            await queue.put({"type": kind, "data": text})
            if budget["left"] <= 0:
                await queue.put({"type": "stderr", "data": "\n[Hub] 출력이 너무 길어 잘렸습니다.\n"})
        await queue.put(None)

    tasks = [asyncio.create_task(pump(proc.stdout, "stdout")), asyncio.create_task(pump(proc.stderr, "stderr"))]  # type: ignore[arg-type]
    done = 0
    timed_out = False
    try:
        while done < len(tasks):
            left = deadline - time.perf_counter()
            if left <= 0:
                timed_out = True
                break
            try:
                item = await asyncio.wait_for(queue.get(), timeout=left)
            except TimeoutError:
                timed_out = True
                break
            if item is None:
                done += 1
            else:
                yield item
    finally:
        # 메인 프로세스가 끝났더라도 같은 그룹에 남은 자식(백그라운드 서버, 포워더)을 정리한다
        if timed_out or proc.returncode is None:
            try:
                await asyncio.wait_for(proc.wait(), timeout=0.2 if not timed_out else 0.01)
            except TimeoutError:
                pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        code = await proc.wait()
        for t in tasks:
            t.cancel()
    yield {"type": "_exit", "code": 124 if timed_out else code, "timed_out": timed_out}


@dataclass
class RunResult:
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    duration_ms: int = 0
    timed_out: bool = False
    error: str = ""


async def run_collect(files: dict[str, str], entry: str, **kw) -> RunResult:
    res = RunResult()
    try:
        async for ev in stream_run(files, entry, **kw):
            if ev["type"] == "stdout":
                res.stdout += ev["data"]
            elif ev["type"] == "stderr":
                res.stderr += ev["data"]
            elif ev["type"] == "exit":
                res.exit_code = ev["code"]
                res.duration_ms = ev["duration_ms"]
                res.timed_out = ev["timed_out"]
    except RunError as e:
        res.error = str(e)
        res.exit_code = 2
    return res
