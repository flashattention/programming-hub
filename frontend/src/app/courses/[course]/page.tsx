import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getCourse, getCourses } from "@/lib/content";
import { CurriculumBoard } from "@/components/learn/curriculum-board";
import { Icon } from "@/components/ui/icon";

export async function generateStaticParams() {
  return (await getCourses()).map((c) => ({ course: c.slug }));
}

export async function generateMetadata(props: PageProps<"/courses/[course]">): Promise<Metadata> {
  const { course } = await props.params;
  const c = await getCourse(course);
  return { title: c?.title ?? "코스", description: c?.description };
}

export default async function CoursePage(props: PageProps<"/courses/[course]">) {
  const { course } = await props.params;
  const [c, all] = await Promise.all([getCourse(course), getCourses()]);
  if (!c) notFound();
  const related = c.related.map((s) => all.find((x) => x.slug === s)).filter((x) => !!x);

  return (
    <main className="mx-auto w-full max-w-5xl px-5 py-12 md:px-8">
      <Link href="/" className="text-xs text-muted hover:text-fg">
        ← 모든 코스
      </Link>
      <div className="mt-4 mb-10 flex items-start gap-4">
        <div className="hidden h-12 w-12 shrink-0 place-items-center rounded-2xl bg-surface-2 sm:grid">
          <Icon name={c.icon} className="h-6 w-6" />
        </div>
        <div className="min-w-0">
          {c.subtitle && <p className="mb-1 text-sm font-medium text-muted">{c.subtitle}</p>}
          <h1 className="text-4xl font-bold tracking-tight">{c.title}</h1>
          <p className="mt-3 max-w-3xl leading-relaxed text-fg-2">{c.description}</p>
          <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
            <span className="tabular-nums">모듈 {c.modules.length}개</span>
            <span className="tabular-nums">강의 {c.lessonCount}개</span>
            <span className="tabular-nums">약 {Math.max(1, Math.round(c.minutes / 60))}시간</span>
            {c.level && <span>{c.level}</span>}
            {c.languages.length > 0 && <span className="font-mono">{c.languages.join(" · ")}</span>}
          </div>
        </div>
      </div>

      {c.lessonCount > 0 ? (
        <CurriculumBoard course={c} />
      ) : (
        <div className="rounded-2xl border border-border bg-surface p-8 text-center text-sm text-muted">이 코스의 강의는 준비 중입니다.</div>
      )}

      {related.length > 0 && (
        <section className="mt-12">
          <h2 className="mb-3 text-sm font-semibold text-muted">함께 들으면 좋은 코스</h2>
          <div className="flex flex-wrap gap-2">
            {related.map((r) => (
              <Link key={r.slug} href={`/courses/${r.slug}`} className="flex items-center gap-2 rounded-xl border border-border bg-surface px-3 py-2 text-sm hover:border-border-strong">
                <Icon name={r.icon} className="h-4 w-4 text-muted" />
                {r.title}
              </Link>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
