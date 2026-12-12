"""exercise/.github/workflows/claude-review.yml 을 구조와 보안 요구 사항으로 검사한다.

정답 문장을 요구하지 않는다. 트리거·권한·상한·인증·리뷰 게시 설정이
SCENARIO.md 의 조건을 만족하는지만 본다.
"""

from __future__ import annotations

import re

from hublab.check import fail, load_yaml, ok, read

PATH = "exercise/.github/workflows/claude-review.yml"
raw = read(PATH)
wf = load_yaml(PATH)

errors: list[str] = []


def err(message: str) -> None:
    errors.append(message)


if not isinstance(wf, dict):
    fail("워크플로 최상위는 YAML 매핑이어야 합니다")

if not isinstance(wf.get("name"), str) or not wf["name"].strip():
    err("name 을 문자열로 두세요")

# PyYAML 은 YAML 1.1 규칙으로 on 을 True 로 읽는다. 두 경우를 모두 처리한다.
on = wf.get("on", wf.get(True))
if not isinstance(on, dict):
    err('"on" 트리거가 없습니다. pull_request 이벤트를 설정하세요')
    on = {}
if "pull_request_target" in on:
    err("pull_request_target 은 쓰지 마세요. 포크 PR 의 코드가 비밀과 함께 실행될 수 있습니다")
pr = on.get("pull_request")
if not isinstance(pr, dict):
    err("on.pull_request 트리거가 없습니다")
    pr = {}
types = pr.get("types", [])
if not isinstance(types, list):
    err("pull_request.types 는 목록이어야 합니다")
    types = []
for needed in ("opened", "synchronize", "ready_for_review", "reopened"):
    if needed not in types:
        err(f"pull_request.types 에 {needed} 가 빠졌습니다")

perms = wf.get("permissions")
if not isinstance(perms, dict):
    err("permissions 는 매핑이어야 합니다. write-all 문자열은 쓸 수 없습니다")
    perms = {}
expected = {"contents": "read", "pull-requests": "read", "issues": "read", "id-token": "write"}
for key, value in expected.items():
    if perms.get(key) != value:
        err(f"permissions.{key} 는 {value} 여야 합니다 (현재 {perms.get(key)!r})")
for key, value in perms.items():
    if key not in expected and value in {"write", "write-all"}:
        err(f"permissions.{key}: {value} 는 이 리뷰 job 에 필요하지 않습니다")

jobs = wf.get("jobs")
if not isinstance(jobs, dict) or not jobs:
    fail("jobs 가 없습니다")

action_steps = []
for job_name, job in jobs.items():
    if not isinstance(job, dict):
        continue
    runs_on = job.get("runs-on")
    if runs_on != "ubuntu-latest" and runs_on != ["ubuntu-latest"]:
        err(f"jobs.{job_name}.runs-on 은 ubuntu-latest 여야 합니다")
    timeout = job.get("timeout-minutes")
    if not isinstance(timeout, int) or isinstance(timeout, bool):
        err(f"jobs.{job_name}.timeout-minutes 를 정수로 두세요 (20 이하)")
    elif not 1 <= timeout <= 20:
        err(f"jobs.{job_name}.timeout-minutes 는 20분 이하여야 합니다 (현재 {timeout})")
    steps = job.get("steps")
    if not isinstance(steps, list):
        err(f"jobs.{job_name}.steps 가 없습니다")
        continue
    for step in steps:
        if isinstance(step, dict) and str(step.get("uses", "")).startswith("anthropics/claude-code-action"):
            action_steps.append((job_name, job, step))

if not action_steps:
    fail("anthropics/claude-code-action 을 사용하는 step 이 없습니다")

job_name, job, action = action_steps[0]
uses = str(action.get("uses", ""))
if not uses.endswith("@v1"):
    err(f"Action 은 @v1 태그를 쓰세요 (현재 {uses})")
if "actions/checkout" not in str(job.get("steps")):
    err("actions/checkout step 이 없습니다")

concurrency = wf.get("concurrency", job.get("concurrency"))
if isinstance(concurrency, str):
    err("concurrency 는 group 과 cancel-in-progress 를 가진 매핑으로 쓰세요")
    concurrency = {}
if not isinstance(concurrency, dict):
    err("concurrency 가 없습니다. 같은 PR 의 이전 실행을 취소하세요")
    concurrency = {}
group = str(concurrency.get("group", ""))
if "pull_request.number" not in group:
    err("concurrency.group 에 ${{ github.event.pull_request.number }} 를 넣으세요")
if concurrency.get("cancel-in-progress") is not True:
    err("concurrency.cancel-in-progress 는 true 여야 합니다")

with_ = action.get("with")
if not isinstance(with_, dict):
    err("Action step 에 with 입력이 없습니다")
    with_ = {}
if with_.get("anthropic_api_key") != "${{ secrets.ANTHROPIC_API_KEY }}":
    err("anthropic_api_key 는 ${{ secrets.ANTHROPIC_API_KEY }} 를 참조해야 합니다")

prompt = str(with_.get("prompt", ""))
if "TODO" in prompt:
    err("prompt 에 TODO 가 남아 있습니다")
if "--comment" not in prompt:
    err("prompt 에 --comment 를 넣어 리뷰를 PR 코멘트로 게시하세요")
if "pull" not in prompt:
    err("prompt 에 PR 을 가리키는 인자(${{ github.repository }}/pull/<번호>)가 없습니다")

args = str(with_.get("claude_args", ""))
if not re.search(r"--max-turns\s+6\b", args):
    err("claude_args 에 --max-turns 6 을 넣으세요")
if "mcp__github_inline_comment__create_inline_comment" not in args:
    err("claude_args 의 --allowedTools 에 mcp__github_inline_comment__create_inline_comment 를 넣으세요")
if "--allowedTools" not in args and "--allowed-tools" not in args:
    err("claude_args 에 --allowedTools 가 없습니다")

if "dangerously-skip-permissions" in raw:
    err("--dangerously-skip-permissions 는 CI 에서 쓰지 마세요")
if re.search(r"sk-ant-[A-Za-z0-9]", raw):
    err("API 키로 보이는 값이 파일에 있습니다. Secrets 를 참조하세요")
if "secrets.GITHUB_TOKEN" in raw or "secrets.github_token" in raw:
    err("github_token: secrets.GITHUB_TOKEN 을 넘기지 마세요. App 인증이 CI 재실행 문제를 피합니다")

if errors:
    fail("워크플로가 요구 사항을 만족하지 않습니다:\n- " + "\n- ".join(errors[:10]) + ("\n- …" if len(errors) > 10 else ""))

print("트리거·권한·상한·인증·리뷰 게시 설정이 모두 기대와 같습니다.")
ok()
