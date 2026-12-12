"use client";

import Link from "next/link";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { KeyRound, Moon, Settings2, Sun, TerminalSquare } from "lucide-react";
import { cn } from "@/lib/utils";
import { hasKey, useSettings } from "@/lib/settings";
import { health } from "@/lib/api";
import { SettingsDialog } from "./settings-dialog";
import { useMounted } from "@/lib/use-mounted";

export function Navbar() {
  const { resolvedTheme, setTheme } = useTheme();
  const mounted = useMounted();
  const keyed = useSettings(hasKey);
  const setOpen = useSettings((s) => s.setOpen);
  const [backend, setBackend] = useState<"unknown" | "up" | "down">("unknown");

  useEffect(() => {
    let alive = true;
    const ping = () => health().then((h) => alive && setBackend(h ? "up" : "down"));
    ping();
    const t = setInterval(ping, 30000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);

  return (
    <>
      <header className="sticky top-0 z-40 h-14 shrink-0 border-b border-border bg-bg/80 backdrop-blur-xl">
        <div className="flex h-full items-center gap-2 px-3 sm:gap-6 md:px-6">
          <Link href="/" aria-label="Programming Hub 홈" className="flex shrink-0 items-center gap-2 font-semibold tracking-tight">
            <span className="grid h-7 w-7 place-items-center rounded-lg bg-accent text-accent-fg">
              <TerminalSquare className="h-4 w-4" />
            </span>
            <span className="text-[15px]">Programming Hub</span>
          </Link>
          <div className="ml-auto flex shrink-0 items-center gap-1 sm:gap-1.5">
            <span
              title={backend === "up" ? "실행 서버 연결됨" : backend === "down" ? "실행 서버에 연결할 수 없음 — 코드 실행이 되지 않습니다" : "확인 중"}
              className="hidden items-center gap-1.5 rounded-full border border-border px-2.5 py-1 text-xs text-muted md:flex"
            >
              <span className={cn("h-1.5 w-1.5 rounded-full", backend === "up" ? "bg-success" : backend === "down" ? "bg-danger" : "bg-muted")} />
              {backend === "up" ? "Runtime" : backend === "down" ? "Offline" : "…"}
            </span>
            <button
              onClick={() => setOpen(true)}
              className="flex items-center gap-1.5 rounded-lg border border-border px-2.5 py-1.5 text-xs text-muted transition-colors hover:text-fg"
            >
              {mounted && keyed ? <Settings2 className="h-3.5 w-3.5" /> : <KeyRound className="h-3.5 w-3.5" />}
              <span className="hidden sm:inline">{mounted && keyed ? "설정" : "설정 · API Key"}</span>
            </button>
            <button
              aria-label="테마 전환"
              onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
              className="grid h-8 w-8 place-items-center rounded-lg text-muted transition-colors hover:bg-surface-2 hover:text-fg"
            >
              {mounted && resolvedTheme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </header>
      <SettingsDialog />
    </>
  );
}
