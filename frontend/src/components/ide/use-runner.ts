"use client";

import { useCallback, useRef, useState } from "react";
import { runCode, type RunEvent } from "@/lib/api";

export type ConsoleLine = { kind: "stdout" | "stderr" | "info" | "error" | "success"; text: string };
export type RunStatus = "idle" | "running" | "ok" | "error";
export type RunMeta = { mock?: boolean; duration?: number; code?: number; graded?: boolean };

/** 저장해 두었다가 다시 보여 줄 실행 결과. */
export type RunSnapshot = { lines: ConsoleLine[]; status: RunStatus; meta: RunMeta | null };

export type ErrorLocation = { file: string; line: number; message: string };

/** 실행 출력에서 사용자 파일의 오류 위치를 찾는다 (Python traceback · tsc · rustc · Node 스택). */
export function parseErrorLocation(output: string, files: string[]): ErrorLocation | null {
  const match = (f: string) => {
    const clean = f.replace(/^file:\/\//, "").replace(/^\.\//, "");
    return files.find((x) => x === clean || clean.endsWith("/" + x)) ?? null;
  };
  // Python: 마지막 프레임이 실제 오류 위치
  let last: ErrorLocation | null = null;
  for (const m of output.matchAll(/File "([^"]+)", line (\d+)/g)) {
    const hit = match(m[1]);
    if (hit) last = { file: hit, line: Number(m[2]), message: "" };
  }
  if (last) {
    const lines = output.trim().split("\n").filter((l) => !l.startsWith("[Hub]") && !/^[✓✗]/.test(l) && l.trim());
    last.message = lines[lines.length - 1] ?? "";
    return last;
  }
  // tsc: a.ts(3,7): error TS2322: …
  const ts = /^(.+?)\((\d+),\d+\): error (TS\d+: .+)$/m.exec(output);
  if (ts) {
    const hit = match(ts[1]);
    if (hit) return { file: hit, line: Number(ts[2]), message: ts[3] };
  }
  // rustc: error[E0382]: … \n  --> a.rs:3:5
  const rs = /^(error(?:\[E\d+\])?: .+)\n\s*--> (.+?):(\d+):\d+/m.exec(output);
  if (rs) {
    const hit = match(rs[2]);
    if (hit) return { file: hit, line: Number(rs[3]), message: rs[1] };
  }
  // Node 스택: at … (file:///…/a.ts:3:5)
  for (const m of output.matchAll(/\(?((?:file:\/\/)?[^\s()]+\.(?:ts|tsx|mts|js|mjs)):(\d+):\d+\)?/g)) {
    const hit = match(m[1]);
    if (hit) return { file: hit, line: Number(m[2]), message: output.trim().split("\n").find((l) => /Error/.test(l)) ?? "" };
  }
  return null;
}

export function useRunner() {
  const [lines, setLines] = useState<ConsoleLine[]>([]);
  const [status, setStatus] = useState<RunStatus>("idle");
  const [meta, setMeta] = useState<RunMeta | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const runningRef = useRef(false);

  const push = (kind: ConsoleLine["kind"], text: string) =>
    setLines((prev) => {
      const last = prev[prev.length - 1];
      // 같은 스트림의 연속 청크는 합쳐서 렌더링 비용을 줄인다
      if (last && last.kind === kind && (kind === "stdout" || kind === "stderr")) return [...prev.slice(0, -1), { kind, text: last.text + text }];
      return [...prev, { kind, text }];
    });

  const run = useCallback(async (files: Record<string, string>, entry: string, opts: { check?: string; timeout?: number } = {}) => {
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    runningRef.current = true;
    setLines([]);
    setStatus("running");
    setMeta(null);
    let output = "";
    let final = "error" as RunStatus;
    try {
      await runCode(
        files,
        entry,
        (e: RunEvent) => {
          if (e.type === "start") setMeta({ mock: e.mock });
          else if (e.type === "step") push("info", `${e.index ? "\n" : ""}$ ${e.label}\n`);
          else if (e.type === "stdout" || e.type === "stderr") {
            output += e.data;
            push(e.type, e.data);
          } else if (e.type === "exit") {
            final = e.code === 0 ? "ok" : "error";
            setMeta({ mock: e.mock, duration: e.duration_ms, code: e.code, graded: e.graded });
            const what = e.graded ? (e.code === 0 ? "통과" : "실패") : `종료 코드 ${e.code}`;
            push(e.code === 0 ? "success" : "error", `\n${e.code === 0 ? "✓" : "✗"} ${what} · ${(e.duration_ms / 1000).toFixed(2)}s\n`);
          } else if (e.type === "error") push("error", e.message + "\n");
        },
        { signal: ctrl.signal, timeout: opts.timeout, check: opts.check },
      );
    } catch (e) {
      if ((e as Error).name === "AbortError") {
        push("info", "\n■ 실행을 중단했습니다.\n");
        final = "idle";
      } else push("error", String(e));
    }
    setStatus(final);
    runningRef.current = false;
    return { ok: final === "ok", output };
  }, []);

  const stop = useCallback(() => abortRef.current?.abort(), []);
  const clear = useCallback(() => {
    setLines([]);
    setStatus("idle");
    setMeta(null);
  }, []);

  /** 저장해 둔 실행 결과를 다시 보여 준다 (실행 중이면 무시). */
  const restore = useCallback((s: RunSnapshot) => {
    if (runningRef.current) return;
    setLines(s.lines);
    setStatus(s.status === "running" ? "idle" : s.status);
    setMeta(s.meta);
  }, []);

  return { lines, status, meta, run, stop, clear, restore };
}
