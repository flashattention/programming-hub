"use client";

import Link from "next/link";
import { ArrowUpRight, BookOpen, Clock3, Sparkles } from "lucide-react";
import { CourseIcon } from "@/components/home/course-icon";
import { courseTheme } from "@/lib/course-theme";
import { useProgress } from "@/lib/settings";
import { useMounted } from "@/lib/use-mounted";

export type CourseCardData = {
  slug: string;
  title: string;
  subtitle: string;
  tagline: string;
  icon: string;
  level: string;
  languages: string[];
  lessonCount: number;
  minutes: number;
  lessonIds: string[];
};

export function CourseCard({ course: c, compact = false }: { course: CourseCardData; compact?: boolean }) {
  const done = useProgress((s) => s.done);
  const mounted = useMounted();
  const t = courseTheme(c.slug);
  const doneCount = mounted ? c.lessonIds.filter((id) => done[id]).length : 0;
  const pct = c.lessonCount ? Math.round((doneCount / c.lessonCount) * 100) : 0;
  const ready = c.lessonCount > 0;
  const hours = Math.max(1, Math.round(c.minutes / 60));

  return (
    <Link
      href={`/courses/${c.slug}`}
      className="group relative flex flex-col overflow-hidden rounded-3xl border bg-surface p-5 shadow-[0_1px_0_rgba(0,0,0,0.02)] transition-all duration-300 hover:-translate-y-1 hover:shadow-xl"
      style={{ borderColor: t.border }}
    >
      <div
        className="pointer-events-none absolute -top-20 -right-16 h-44 w-44 rounded-full opacity-60 blur-3xl transition-opacity duration-500 group-hover:opacity-100"
        style={{ background: t.glow }}
      />
      <div className="absolute inset-x-0 top-0 h-px" style={{ background: `linear-gradient(90deg, transparent, ${t.color}, transparent)` }} />

      <div className="relative flex items-start gap-3.5">
        <div
          className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl border transition-transform duration-300 group-hover:scale-105"
          style={{ background: t.soft, borderColor: t.border, boxShadow: `0 8px 24px ${t.glow}` }}
        >
          <CourseIcon slug={c.slug} className="h-7 w-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h3 className="truncate text-[17px] font-semibold tracking-tight">{c.title}</h3>
            {c.slug === "ai-agent" && (
              <span className="inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold" style={{ background: t.soft, color: t.color }}>
                <Sparkles className="h-3 w-3" /> NEW
              </span>
            )}
          </div>
          <p className="mt-1 line-clamp-2 text-[13px] leading-relaxed text-muted">{compact ? c.tagline : c.subtitle}</p>
        </div>
        <span
          className="grid h-8 w-8 shrink-0 place-items-center rounded-full border transition-all duration-300 group-hover:scale-105"
          style={{ color: t.color, borderColor: t.border, background: t.soft }}
          aria-hidden="true"
        >
          <ArrowUpRight className="h-4 w-4 transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
        </span>
      </div>

      {!compact && <p className="relative mt-4 line-clamp-2 text-sm leading-relaxed text-fg-2">{c.tagline}</p>}

      <div className="relative mt-4 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[11px] text-muted">
        {ready ? (
          <>
            <span className="inline-flex items-center gap-1 tabular-nums">
              <BookOpen className="h-3.5 w-3.5" /> {c.lessonCount}강
            </span>
            <span className="inline-flex items-center gap-1 tabular-nums">
              <Clock3 className="h-3.5 w-3.5" /> {hours}시간
            </span>
          </>
        ) : (
          <span>준비 중</span>
        )}
        {c.level && <span className="rounded-full bg-surface-2 px-2 py-0.5">{c.level}</span>}
        {!compact && c.languages.length > 0 && <span className="font-mono text-[10px] tracking-wide">{c.languages.join(" · ")}</span>}
      </div>

      <div className="relative mt-auto pt-4">
        {doneCount > 0 ? (
          <div className="flex items-center gap-2">
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-3">
              <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, background: t.color }} />
            </div>
            <span className="text-[11px] text-muted tabular-nums">{pct}%</span>
          </div>
        ) : (
          <div className="flex items-center justify-between text-[11px] text-muted">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full" style={{ background: t.color }} />
              {t.label}
            </span>
            <span className="opacity-0 transition-opacity group-hover:opacity-100" style={{ color: t.color }}>
              시작하기 →
            </span>
          </div>
        )}
      </div>
    </Link>
  );
}
