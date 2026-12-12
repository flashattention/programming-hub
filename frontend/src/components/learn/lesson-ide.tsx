"use client";

import { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useState } from "react";
import { CheckCheck, Eye, FileCode2, FileText, FlaskConical, KeyRound, ListRestart, Lock, Play, RotateCcw, Square, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { hasKey, useProgress, useSettings } from "@/lib/settings";
import { clearSavedViews, CodeEditor, type EditorMarker } from "@/components/ide/code-editor";
import { ConsolePanel } from "@/components/ide/console-panel";
import { parseErrorLocation, useRunner, type RunSnapshot } from "@/components/ide/use-runner";
import { SplitGroup, SplitHandle, SplitPanel } from "@/components/ui/split";

export type LessonIDEHandle = { openSnippet: (code: string, lang: string) => void };

const RUNNABLE = /\.(py|ts|tsx|mts|js|mjs|rs|sh|sql)$/;
export const SNIPPET_EXT: Record<string, string> = {
  python: "py", py: "py", typescript: "ts", ts: "ts", tsx: "tsx", javascript: "js", js: "js", rust: "rs", rs: "rs", bash: "sh", sh: "sh", shell: "sh", sql: "sql",
};

const isRunnable = (p: string) => RUNNABLE.test(p);
const isExerciseEntry = (p: string) => /^exercise\.\w+$/.test(p) && isRunnable(p);
const isSolution = (p: string) => /^solution\.\w+$/.test(p) || p.startsWith("solution/");
const isScratch = (p: string) => p.startsWith("scratch_");
const isCheck = (p: string) => p === "check.py";

function tabLabel(p: string) {
  if (/^exercise\.\w+$/.test(p)) return "실습 과제";
  if (/^solution\.\w+$/.test(p)) return "정답 코드";
  if (p.startsWith("solution/")) return `정답 · ${p.slice(9)}`;
  return p.replace(/^examples\//, "").replace(/^exercise\//, "");
}

function rank(p: string) {
  if (p.startsWith("examples/")) return 0;
  if (/^exercise\.\w+$/.test(p) || p.startsWith("exercise/")) return 1;
  if (isScratch(p)) return 3;
  if (isSolution(p)) return 4;
  return 2;
}
const orderFiles = (paths: string[]) => [...new Set(paths)].sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));

/** 처음 열어 둘 탭: 실행 예제와 과제 파일. 데이터·보조 파일과 채점 스크립트는 '+ 파일' 로 연다. */
const initialTabs = (files: Record<string, string>) =>
  orderFiles(Object.keys(files).filter((p) => !isSolution(p) && !isCheck(p) && ((p.startsWith("examples/") && isRunnable(p) && p.split("/").length === 2) || /^exercise\.\w+$/.test(p) || p.startsWith("exercise/"))));

/** 강의별로 저장하는 IDE 상태 */
type IDEState = { open: string[]; active: string; showSolution: boolean; run: RunSnapshot | null };
const MAX_SAVED_RUN = 400_000;

export const LessonIDE = forwardRef<LessonIDEHandle, { lessonId: string; files: Record<string, string>; requiresKey: boolean }>(
  function LessonIDE({ lessonId, files: original, requiresKey }, ref) {
    const storageKey = `hub-code:${lessonId}`;
    const ideKey = `hub-ide:${lessonId}`;
    const [files, setFiles] = useState<Record<string, string>>(original);
    const [hydrated, setHydrated] = useState(false);
    const [showSolution, setShowSolution] = useState(false);
    const [open, setOpen] = useState<string[]>(() => {
      const tabs = initialTabs(original);
      return tabs.length ? tabs : orderFiles(Object.keys(original).filter((p) => !isSolution(p) && !isCheck(p))).slice(0, 4);
    });
    const [active, setActive] = useState<string>(() => open[0] ?? Object.keys(original)[0]);
    const [markers, setMarkers] = useState<Record<string, EditorMarker[]>>({});
    const [reveal, setReveal] = useState<{ line: number; nonce: number } | null>(null);
    const runner = useRunner();
    const keyed = useSettings(hasKey);
    const setOpenSettings = useSettings((s) => s.setOpen);
    const markDone = useProgress((s) => s.markDone);

    const exerciseEntry = useMemo(() => Object.keys(original).find(isExerciseEntry), [original]);
    const hasCheck = original["check.py"] !== undefined;
    const hasExerciseDir = useMemo(() => Object.keys(original).some((p) => p.startsWith("exercise/")), [original]);
    const canGrade = !!exerciseEntry || (hasCheck && hasExerciseDir);
    const solutionFiles = useMemo(() => Object.keys(original).filter(isSolution), [original]);

    // 저장된 수정본과 IDE 상태(탭, 마지막 실행 결과) 복원
    useEffect(() => {
      let scratch: string[] = [];
      try {
        const saved = JSON.parse(localStorage.getItem(storageKey) || "null");
        if (saved && typeof saved === "object") {
          setFiles((f) => ({ ...f, ...saved }));
          scratch = Object.keys(saved).filter(isScratch);
          if (scratch.length) setOpen((o) => orderFiles([...o, ...scratch]));
        }
      } catch {}
      try {
        const st = JSON.parse(localStorage.getItem(ideKey) || "null") as Partial<IDEState> | null;
        if (st && typeof st === "object") {
          const exists = (p: string) => original[p] !== undefined || scratch.includes(p);
          const tabs = Array.isArray(st.open) ? st.open.filter(exists) : [];
          if (tabs.length) setOpen(orderFiles(tabs));
          if (st.active && exists(st.active)) setActive(st.active);
          if (st.showSolution) setShowSolution(true);
          if (st.run && Array.isArray(st.run.lines)) runner.restore(st.run);
        }
      } catch {}
      setHydrated(true);
      // 처음 한 번만 복원한다
    }, [storageKey, ideKey]); // eslint-disable-line react-hooks/exhaustive-deps

    // 원본과 다른 파일만 저장
    useEffect(() => {
      if (!hydrated) return;
      const diff = Object.fromEntries(Object.entries(files).filter(([k, v]) => original[k] !== v));
      try {
        if (Object.keys(diff).length) localStorage.setItem(storageKey, JSON.stringify(diff));
        else localStorage.removeItem(storageKey);
      } catch {}
    }, [files, hydrated, original, storageKey]);

    // 탭과 마지막 실행 결과 저장 (실행 중에는 끝난 뒤에 저장)
    const running = runner.status === "running";
    useEffect(() => {
      if (!hydrated || running) return;
      const run: RunSnapshot | null = runner.lines.length ? { lines: runner.lines, status: runner.status, meta: runner.meta } : null;
      const state: IDEState = { open, active, showSolution, run };
      try {
        let json = JSON.stringify(state);
        if (json.length > MAX_SAVED_RUN) json = JSON.stringify({ ...state, run: null });
        localStorage.setItem(ideKey, json);
      } catch {}
    }, [hydrated, running, open, active, showSolution, runner.lines, runner.status, runner.meta, ideKey]);

    const resetAll = () => {
      if (!confirm("이 강의의 모든 코드를 원본으로 되돌릴까요? 직접 고친 내용과 새로 만든 파일이 사라집니다.")) return;
      setFiles(original);
      const next = initialTabs(original);
      setOpen(next);
      setActive(next[0] ?? Object.keys(original)[0]);
      setShowSolution(false);
      setMarkers({});
      runner.clear();
      clearSavedViews(`${lessonId}/`);
    };
    const anyModified = Object.keys(files).some((p) => original[p] !== files[p]);

    useImperativeHandle(ref, () => ({
      openSnippet: (code: string, lang: string) => {
        const ext = SNIPPET_EXT[lang] ?? "txt";
        let n = 1;
        while (files[`scratch_${n}.${ext}`] !== undefined) n++;
        const p = `scratch_${n}.${ext}`;
        setFiles((f) => ({ ...f, [p]: code }));
        setOpen((o) => orderFiles([...o, p]));
        setActive(p);
      },
    }));

    const execute = useCallback(
      async (entry: string, check: string | undefined, counts: boolean) => {
        if (runner.status === "running") return;
        setMarkers({});
        const res = await runner.run(files, entry, { check, timeout: 45 });
        if (!res.ok) {
          const loc = parseErrorLocation(res.output, Object.keys(files));
          if (loc) {
            setMarkers({ [loc.file]: [{ line: loc.line, message: loc.message }] });
            if (loc.file === active) setReveal({ line: loc.line, nonce: Date.now() });
          }
        } else if (counts) markDone(lessonId); // 과제 통과 → 강의 완료 처리
      },
      [active, files, lessonId, markDone, runner],
    );

    /** ▶ 실행: 지금 보고 있는 파일을 실행한다. 과제·정답 파일이면 채점 스크립트까지 돌린다. */
    const run = useCallback(() => {
      if (!isRunnable(active)) return;
      const graded = isExerciseEntry(active) || /^solution\.\w+$/.test(active);
      execute(active, graded && hasCheck ? "check.py" : undefined, isExerciseEntry(active));
    }, [active, execute, hasCheck]);

    /** ✓ 채점: 과제를 실행하고 검증한다. */
    const grade = useCallback(() => {
      if (exerciseEntry) execute(exerciseEntry, hasCheck ? "check.py" : undefined, true);
      else if (hasCheck) execute("check.py", undefined, true);
    }, [execute, exerciseEntry, hasCheck]);

    const jump = (file: string, line: number) => {
      const hit = Object.keys(files).find((f) => f === file || file.endsWith("/" + f));
      if (!hit) return;
      if (!open.includes(hit)) setOpen((o) => orderFiles([...o, hit]));
      setActive(hit);
      setTimeout(() => setReveal({ line, nonce: Date.now() }), 50);
    };

    const closeTab = (p: string) => {
      const next = open.filter((x) => x !== p);
      setOpen(next);
      if (isScratch(p))
        setFiles((f) => {
          const rest = { ...f };
          delete rest[p];
          return rest;
        });
      if (isSolution(p) && !next.some(isSolution)) setShowSolution(false);
      if (active === p) setActive(next[0]);
    };

    const isModified = (p: string) => original[p] !== undefined && original[p] !== files[p];
    const helpers = useMemo(() => Object.keys(original).filter((p) => !open.includes(p) && !isSolution(p)).sort(), [open, original]);
    const activeRunnable = isRunnable(active ?? "");
    const closable = (p: string) => !initialTabs(original).includes(p);

    return (
      <div className="flex h-full min-h-0 flex-col bg-surface">
        {/* 탭 바 */}
        <div className="flex h-10 shrink-0 items-stretch border-b border-border bg-surface-2/60">
          <div className="flex min-w-0 flex-1 items-stretch overflow-x-auto">
            {open.map((p) => (
              <div
                key={p}
                onClick={() => setActive(p)}
                className={cn(
                  "group flex shrink-0 cursor-pointer items-center gap-1.5 border-r border-border px-3 text-[12.5px] transition-colors",
                  active === p ? "bg-surface text-fg" : "text-muted hover:text-fg",
                )}
              >
                {/^exercise\.\w+$/.test(p) || p.startsWith("exercise/") ? (
                  <FlaskConical className="h-3.5 w-3.5 text-accent" />
                ) : isSolution(p) ? (
                  <Lock className="h-3.5 w-3.5 opacity-60" />
                ) : isRunnable(p) ? (
                  <FileCode2 className="h-3.5 w-3.5 opacity-60" />
                ) : (
                  <FileText className="h-3.5 w-3.5 opacity-60" />
                )}
                <span className="font-mono">{tabLabel(p)}</span>
                {isModified(p) && <span className="h-1.5 w-1.5 rounded-full bg-accent" />}
                {closable(p) && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      closeTab(p);
                    }}
                    className="rounded p-0.5 opacity-0 group-hover:opacity-100 hover:bg-surface-3"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
            ))}
            {helpers.length > 0 && (
              <select
                value=""
                onChange={(e) => {
                  const p = e.target.value;
                  if (!p) return;
                  setOpen((o) => orderFiles([...o, p]));
                  setActive(p);
                }}
                className="shrink-0 cursor-pointer bg-transparent px-2 font-mono text-[11px] text-muted outline-none hover:text-fg"
                title="다른 파일 열기 (데이터·보조 파일, 채점 스크립트)"
              >
                <option value="">+ 파일 {helpers.length}</option>
                {helpers.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-1 px-2">
            {solutionFiles.length > 0 && !showSolution && (
              <button
                onClick={() => {
                  setShowSolution(true);
                  setOpen((o) => orderFiles([...o, ...solutionFiles]));
                  setActive(solutionFiles[0]);
                }}
                className="flex items-center gap-1 rounded-md px-2 py-1 text-[11px] text-muted hover:bg-surface-3 hover:text-fg"
                title="정답 보기"
              >
                <Eye className="h-3.5 w-3.5" /> 정답
              </button>
            )}
            <button
              onClick={resetAll}
              disabled={!anyModified}
              className="rounded-md p-1.5 text-muted hover:bg-surface-3 hover:text-fg disabled:opacity-30"
              title="이 강의의 모든 코드를 원본으로 되돌리기"
            >
              <ListRestart className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => original[active] !== undefined && setFiles((f) => ({ ...f, [active]: original[active] }))}
              disabled={!isModified(active)}
              className="rounded-md p-1.5 text-muted hover:bg-surface-3 hover:text-fg disabled:opacity-30"
              title="이 파일을 원래대로 되돌리기"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
            {running ? (
              <button onClick={runner.stop} className="flex items-center gap-1.5 rounded-lg bg-danger px-3 py-1.5 text-xs font-semibold text-white">
                <Square className="h-3 w-3 fill-current" /> 중지
              </button>
            ) : (
              <>
                {canGrade && (
                  <button
                    onClick={grade}
                    className="flex items-center gap-1.5 rounded-lg border border-border-strong px-2.5 py-1.5 text-xs font-semibold transition hover:border-accent"
                    title="과제를 실행하고 자동 채점합니다"
                  >
                    <CheckCheck className="h-3.5 w-3.5" /> 채점
                  </button>
                )}
                <button
                  onClick={run}
                  disabled={!activeRunnable}
                  className="flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-xs font-semibold text-accent-fg shadow-sm transition hover:brightness-110 disabled:opacity-30"
                  title={activeRunnable ? "이 파일 실행 (⌘/Ctrl + Enter)" : "실행할 수 있는 파일이 아닙니다"}
                >
                  <Play className="h-3 w-3 fill-current" /> 실행
                </button>
              </>
            )}
          </div>
        </div>

        {requiresKey && !keyed && (
          <button
            onClick={() => setOpenSettings(true)}
            className="flex shrink-0 items-center gap-2 border-b border-border bg-warning/10 px-3 py-1.5 text-left text-[11.5px] text-warning"
          >
            <KeyRound className="h-3.5 w-3.5 shrink-0" />이 강의는 실제 LLM 응답을 보면 더 잘 이해됩니다. 지금은 Mock 모드로 실행됩니다. → API Key 설정
          </button>
        )}

        <SplitGroup orientation="vertical" className="min-h-0 flex-1">
          <SplitPanel defaultSize="64" minSize="20">
            {files[active] !== undefined ? (
              <CodeEditor
                path={`${lessonId}/${active}`}
                value={files[active]}
                onChange={(v) => setFiles((f) => ({ ...f, [active]: v }))}
                readOnly={isSolution(active) && original[active] !== undefined && !/^solution\.\w+$/.test(active)}
                markers={markers[active]}
                onRun={activeRunnable ? run : canGrade ? grade : undefined}
                revealLine={reveal}
                persistView
              />
            ) : (
              <div className="grid h-full place-items-center text-sm text-muted">파일을 선택하세요</div>
            )}
          </SplitPanel>
          <SplitHandle vertical />
          <SplitPanel defaultSize="36" minSize="10">
            <ConsolePanel lines={runner.lines} status={runner.status} mock={requiresKey ? runner.meta?.mock : undefined} onClear={runner.clear} onJump={jump} />
          </SplitPanel>
        </SplitGroup>
      </div>
    );
  },
);
