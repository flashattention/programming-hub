"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Icon } from "@/components/ui/icon";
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
  const doneCount = mounted ? c.lessonIds.filter((id) => done[id]).length : 0;
  const pct = c.lessonCount ? Math.round((doneCount / c.lessonCount) * 100) : 0;
  const ready = c.lessonCount > 0;

  return (
    <Link
      href={`/courses/${c.slug}`}
      className="group flex flex-col rounded-2xl border border-border bg-surface p-5 transition-colors hover:border-border-strong"
    >
      <div className="flex items-start gap-3.5">
        <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-fg">
          <Icon name={c.icon} className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="flex items-center gap-1.5 text-[17px] font-semibold tracking-tight">
            {c.title}
            <ArrowRight className="h-4 w-4 -translate-x-1 text-muted opacity-0 transition group-hover:translate-x-0 group-hover:opacity-100" />
          </h3>
          <p className="mt-0.5 text-[13px] text-muted">{compact ? c.tagline : c.subtitle}</p>
        </div>
      </div>
      {!compact && <p className="mt-3.5 text-sm leading-relaxed text-fg-2">{c.tagline}</p>}
      <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
        {ready ? (
          <>
            <span className="tabular-nums">강의 {c.lessonCount}개</span>
            <span className="tabular-nums">약 {Math.max(1, Math.round(c.minutes / 60))}시간</span>
          </>
        ) : (
          <span>준비 중</span>
        )}
        {c.level && <span>{c.level}</span>}
        {!compact && c.languages.length > 0 && <span className="font-mono">{c.languages.join(" · ")}</span>}
      </div>
      {doneCount > 0 && (
        <div className="mt-3 flex items-center gap-2">
          <div className="h-1 flex-1 overflow-hidden rounded-full bg-surface-3">
            <div className="h-full rounded-full bg-success" style={{ width: `${pct}%` }} />
          </div>
          <span className="text-[11px] text-muted tabular-nums">{pct}%</span>
        </div>
      )}
    </Link>
  );
}
