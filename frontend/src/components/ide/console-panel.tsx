"use client";

import { useEffect, useRef } from "react";
import { Loader2, Terminal, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ConsoleLine, RunStatus } from "./use-runner";

const KIND_CLASS: Record<ConsoleLine["kind"], string> = {
  stdout: "text-fg-2",
  stderr: "text-danger/90",
  info: "text-muted",
  error: "text-danger font-medium",
  success: "text-success font-medium",
};

// 클릭해서 에디터로 이동할 수 있는 오류 위치: Python traceback · tsc · rustc
const LOCATION = /(File "[^"]+", line \d+|[\w./-]+\.(?:ts|tsx|mts)\(\d+,\d+\)|--> [\w./-]+\.rs:\d+:\d+)/g;
const parseLocation = (s: string): [string, number] | null => {
  let m = /File "([^"]+)", line (\d+)/.exec(s);
  if (m) return m[1].includes("site-packages") || m[1].startsWith("<") ? null : [m[1], Number(m[2])];
  m = /^([\w./-]+)\((\d+),\d+\)$/.exec(s);
  if (m) return [m[1], Number(m[2])];
  m = /^--> ([\w./-]+):(\d+):\d+$/.exec(s);
  return m ? [m[1], Number(m[2])] : null;
};

/** 실행 결과 콘솔. 오류 위치를 클릭하면 에디터로 이동한다. */
export function ConsolePanel({
  lines,
  status,
  mock,
  onClear,
  onJump,
}: {
  lines: ConsoleLine[];
  status: RunStatus;
  /** LLM 을 쓰는 강의에서만 넘긴다: Mock / 실제 모델 배지 */
  mock?: boolean;
  onClear: () => void;
  onJump?: (file: string, line: number) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.scrollTo({ top: ref.current.scrollHeight });
  }, [lines]);

  const renderText = (text: string) => {
    if (!onJump) return text;
    return text.split(LOCATION).map((p, i) => {
      const loc = i % 2 ? parseLocation(p) : null;
      if (!loc) return <span key={i}>{p}</span>;
      return (
        <button key={i} onClick={() => onJump(loc[0], loc[1])} className="underline decoration-dotted underline-offset-2 hover:text-accent">
          {p}
        </button>
      );
    });
  };

  return (
    <div className="flex h-full min-h-0 flex-col bg-surface">
      <div className="flex h-9 shrink-0 items-center gap-2 border-b border-border px-3 text-xs">
        <Terminal className="h-3.5 w-3.5 text-muted" />
        <span className="font-medium">출력</span>
        {status === "running" && <Loader2 className="h-3.5 w-3.5 animate-spin text-accent" />}
        {mock !== undefined && (
          <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium", mock ? "bg-warning/15 text-warning" : "bg-success/15 text-success")}>
            {mock ? "Mock LLM" : "실제 LLM"}
          </span>
        )}
        <div className="ml-auto flex items-center gap-1">
          <button onClick={onClear} title="지우기" className="rounded p-1 text-muted hover:bg-surface-2 hover:text-fg">
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
      <div ref={ref} className="min-h-0 flex-1 overflow-auto bg-code px-3 py-2 font-mono text-[12.5px] leading-relaxed">
        {lines.length === 0 ? (
          <div className="pt-1 text-muted">▶ 실행(⌘/Ctrl + Enter)하면 결과가 여기에 표시됩니다.</div>
        ) : (
          lines.map((l, i) => (
            <pre key={i} className={cn("break-words whitespace-pre-wrap", KIND_CLASS[l.kind])}>
              {l.kind === "stderr" || l.kind === "stdout" ? renderText(l.text) : l.text}
            </pre>
          ))
        )}
      </div>
    </div>
  );
}
