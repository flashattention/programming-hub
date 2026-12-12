# 상황: PR 리뷰 자동화를 켜 달라는 요청

orders-api 팀이 Claude Code GitHub Action으로 PR 1차 리뷰를 자동화하려 합니다.
보안 검토에서 다음 조건이 나왔습니다.

## 요구 사항

1. **트리거**: PR이 열리거나(`opened`), 새 커밋으로 수정되거나(`synchronize`),
   다시 리뷰 가능해지거나(`ready_for_review`), 재 opened(`reopened`) 때 실행한다.
2. **권한**: 리뷰만 하므로 읽기 전용이다.
   - `contents: read`
   - `pull-requests: read`
   - `issues: read`
   - `id-token: write` (Action 인증에 필요)
   - `write-all`이나 개별 `write` 권한은 쓰지 않는다.
3. **동시성**: 같은 PR에 리뷰가 겹치지 않게 PR 번호 기준 그룹을 만들고,
   이전 실행은 취소한다.
4. **시간 상한**: job 전체 20분.
5. **Action**: `anthropics/claude-code-action@v1`, 체크아웃은 `actions/checkout@v6`.
6. **인증**: `anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}`.
7. **리뷰 게시**: `prompt`에 `--comment`를 넣어 PR 코멘트로 결과를 보낸다.
   `claude_args`에서 인라인 코멘트 도구
   `mcp__github_inline_comment__create_inline_comment`를 허용한다.
8. **비용 상한**: `claude_args`에 `--max-turns 6`.
9. **금지**: `pull_request_target`, `permissions: write-all`,
   `--dangerously-skip-permissions`, 저장소에 하드코딩한 API 키,
   `github_token: ${{ secrets.GITHUB_TOKEN }}`(Claude의 커밋이 CI를 다시 트리거하지 않게 하려면 App 인증을 쓴다).

## 힌트

- YAML에서 `on:`은 그대로 두어도 되지만, 파서에 따라 boolean 키로 읽힐 수 있다.
  채점기는 두 경우를 모두 처리한다.
- `claude_args`는 한 줄 문자열이다. 내부 따옴표에 주의한다.
- `concurrency.group`에는 `${{ github.event.pull_request.number }}`를 넣는다.
