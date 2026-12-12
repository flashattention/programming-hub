"use client";

import { useEffect, useState } from "react";
import { Eye, EyeOff, ShieldCheck, X } from "lucide-react";
import { useSettings } from "@/lib/settings";

function KeyField({ label, placeholder, value, onChange }: { label: string; placeholder: string; value: string; onChange: (v: string) => void }) {
  const [show, setShow] = useState(false);
  return (
    <div>
      <label className="mb-1.5 block text-sm font-medium">{label}</label>
      <div className="relative">
        <input
          type={show ? "text" : "password"}
          value={value}
          onChange={(e) => onChange(e.target.value.trim())}
          placeholder={placeholder}
          autoComplete="off"
          className="w-full rounded-lg border border-border bg-bg px-3 py-2 pr-9 font-mono text-sm outline-none focus:border-border-strong"
        />
        <button onClick={() => setShow(!show)} aria-label="키 보기" className="absolute top-1/2 right-2 -translate-y-1/2 text-muted hover:text-fg">
          {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
    </div>
  );
}

export function SettingsDialog() {
  const s = useSettings();

  useEffect(() => {
    if (!s.open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && s.setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [s, s.open]);

  if (!s.open) return null;

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/40 p-4 backdrop-blur-sm" onClick={() => s.setOpen(false)}>
      <div className="fade-in max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-2xl border border-border bg-surface p-6 shadow-soft" onClick={(e) => e.stopPropagation()}>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-lg font-semibold">설정</h2>
          <button onClick={() => s.setOpen(false)} aria-label="닫기" className="rounded-lg p-1 text-muted hover:bg-surface-2 hover:text-fg">
            <X className="h-4 w-4" />
          </button>
        </div>
        <p className="mb-5 text-sm leading-relaxed text-muted">
          API 키는 <b className="text-fg-2">선택 사항</b>입니다. 키가 없어도 모든 예제와 과제가 Mock LLM으로 실행됩니다. LLM을 쓰는 강의(FDE·Claude·RAG·NLP)에서 실제 모델의 응답을 보고 싶을 때만 넣으세요.
        </p>

        <div className="space-y-4">
          <KeyField label="Anthropic API Key" placeholder="sk-ant-..." value={s.anthropicKey} onChange={(v) => s.set({ anthropicKey: v })} />
          <KeyField label="OpenAI API Key" placeholder="sk-..." value={s.openaiKey} onChange={(v) => s.set({ openaiKey: v })} />
        </div>

        <label className="mt-3 flex items-center gap-2 text-xs text-fg-2">
          <input type="checkbox" checked={s.rememberKey} onChange={(e) => s.set({ rememberKey: e.target.checked })} className="accent-[var(--accent)]" />
          이 브라우저에 계속 기억 (공용 PC에서는 끄세요)
        </label>

        <div className="mt-4 rounded-xl border border-border bg-surface-2/60 p-3 text-xs leading-relaxed text-muted">
          <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-fg-2">
            <ShieldCheck className="h-3.5 w-3.5 text-success" /> 키는 이렇게 다뤄집니다
          </div>
          <ul className="list-disc space-y-1 pl-4">
            <li>{s.rememberKey ? "이 브라우저(localStorage)에 저장되고" : "이 탭에만 보관되어 탭을 닫으면 지워지고"}, ▶ 실행할 때만 서버로 전달됩니다. 서버는 키를 저장하거나 기록하지 않습니다.</li>
            <li>
              실행되는 코드에는 <b className="text-fg-2">진짜 키가 전달되지 않습니다.</b> 서버의 키 프록시가 LLM 추론 API 요청에만 키를 붙입니다.
            </li>
            <li>실행 샌드박스는 외부 네트워크에 접근할 수 없습니다(키 프록시만 예외).</li>
            <li>사용 한도를 건 전용 키를 새로 만들어 쓰기를 권합니다.</li>
          </ul>
        </div>

        <div className="mt-5">
          <label className="mb-1.5 block text-sm font-medium">실습 모델 (선택)</label>
          <input
            value={s.model}
            onChange={(e) => s.set({ model: e.target.value.trim() })}
            placeholder="비우면 기본 모델 (claude-haiku-5-5)"
            className="w-full rounded-lg border border-border bg-bg px-3 py-2 font-mono text-sm outline-none focus:border-border-strong"
          />
        </div>

        <div className="mt-5">
          <label className="mb-1.5 block text-sm font-medium">에디터 글꼴 크기 · {s.editorFontSize}px</label>
          <input type="range" min={11} max={18} value={s.editorFontSize} onChange={(e) => s.set({ editorFontSize: Number(e.target.value) })} className="w-full accent-[var(--accent)]" />
        </div>
      </div>
    </div>
  );
}
