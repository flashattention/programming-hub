"use client";

import { useSettings } from "./settings";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export type RunEvent =
  | { type: "start"; mock: boolean; entry: string; steps: string[] }
  | { type: "step"; index: number; label: string; kind: "compile" | "run" | "check" }
  | { type: "stdout" | "stderr"; data: string }
  | { type: "exit"; code: number; timed_out: boolean; duration_ms: number; mock: boolean; graded: boolean }
  | { type: "error"; message: string };

export type Toolchains = { python: string; python_free_threaded: boolean; node: boolean; rust: boolean; netns: boolean };

async function errorText(res: Response) {
  try {
    const j = await res.json();
    return j.detail || JSON.stringify(j);
  } catch {
    return `${res.status} ${res.statusText}`;
  }
}

/** 백엔드에서 코드를 실행하고 NDJSON 이벤트를 콜백으로 전달한다. check 를 주면 엔트리 실행 뒤 채점 스크립트를 돌린다. */
export async function runCode(
  files: Record<string, string>,
  entry: string,
  onEvent: (e: RunEvent) => void,
  opts: { check?: string; timeout?: number; signal?: AbortSignal } = {},
) {
  const { anthropicKey, openaiKey, model } = useSettings.getState();
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/run`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        ...(anthropicKey ? { "x-anthropic-key": anthropicKey } : {}),
        ...(openaiKey ? { "x-openai-key": openaiKey } : {}),
      },
      body: JSON.stringify({ files, entry, check: opts.check ?? null, timeout: opts.timeout ?? 30, model: model || null }),
      signal: opts.signal,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    onEvent({ type: "error", message: `실행 서버(${API_URL})에 연결할 수 없습니다. 백엔드가 실행 중인지 확인하세요.` });
    return;
  }
  if (!res.ok || !res.body) {
    onEvent({ type: "error", message: await errorText(res) });
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, idx).trim();
      buf = buf.slice(idx + 1);
      if (line) onEvent(JSON.parse(line));
    }
  }
}

export async function health(): Promise<{ ok: boolean; toolchains: Toolchains } | null> {
  try {
    const res = await fetch(`${API_URL}/api/health`);
    return res.ok ? res.json() : null;
  } catch {
    return null;
  }
}
