"""Rust 샌드박스 준비: sandbox/rust 의 크레이트를 빌드하고 data/rust/externs.json 을 만든다.

    uv run python scripts/setup_rust.py

러너(app/runner.py)는 externs.json 을 읽어 사용자 코드를 아래처럼 컴파일한다.
    rustc --edition 2024 -L dependency=<deps_dir> --extern serde=<rlib> ... main.rs
같은 rustc 로 빌드한 rlib 만 링크할 수 있으므로, rustup 으로 툴체인을 바꾸면 이 스크립트를 다시 실행한다.
"""

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
PROJECT = BACKEND / "sandbox" / "rust"
DATA = Path(os.getenv("HUB_DATA_DIR", BACKEND / "data"))
OUT = DATA / "rust"


def main() -> None:
    cargo = shutil.which("cargo") or str(Path.home() / ".cargo" / "bin" / "cargo")
    target = OUT / "target"
    jobs = os.getenv("HUB_RUST_JOBS", "4")
    cmd = [cargo, "build", "--release", "--message-format=json", "-j", jobs, "--manifest-path", str(PROJECT / "Cargo.toml"), "--target-dir", str(target)]
    print("빌드 중:", " ".join(cmd), file=sys.stderr)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr[-4000:])
        sys.exit(1)
    direct = {name.replace("-", "_") for name in tomllib.loads((PROJECT / "Cargo.toml").read_text())["dependencies"]}
    externs: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if msg.get("reason") != "compiler-artifact":
            continue
        tgt = msg["target"]
        name = tgt["name"].replace("-", "_")
        if name not in direct or not ({"lib", "rlib", "proc-macro"} & set(tgt["kind"])):
            continue
        rlibs = [f for f in msg["filenames"] if f.endswith((".rlib", ".so"))]
        if rlibs:
            externs[name] = rlibs[0]
    missing = sorted(direct - externs.keys())
    if missing:
        print("경고: rlib 을 찾지 못한 크레이트:", missing, file=sys.stderr)
    # cargo 1.9x 이후에는 산출물이 target/release/build/<pkg>/<hash>/out/ 에 흩어져 있다.
    # rustc -L dependency=… 에 넘길 수 있게 모든 rlib/rmeta/so 를 한 폴더로 모은다(하드 링크, 안 되면 복사).
    deps = OUT / "deps"
    shutil.rmtree(deps, ignore_errors=True)
    deps.mkdir(parents=True)
    for f in list(target.rglob("*.rlib")) + list(target.rglob("*.rmeta")) + list(target.rglob("*.so")):
        if f.is_file() and "incremental" not in f.parts and not (deps / f.name).exists():
            try:
                os.link(f, deps / f.name)
            except OSError:
                shutil.copy2(f, deps / f.name)
    externs = {k: str(deps / Path(v).name) for k, v in externs.items()}
    rustc = subprocess.run([shutil.which("rustc") or str(Path.home() / ".cargo" / "bin" / "rustc"), "--version"], capture_output=True, text=True).stdout.strip()
    info = {"rustc": rustc, "edition": "2024", "deps_dir": str(deps), "externs": dict(sorted(externs.items()))}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "externs.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
    print(f"완료: {len(externs)}개 크레이트 → {OUT / 'externs.json'} ({rustc})")


if __name__ == "__main__":
    main()
