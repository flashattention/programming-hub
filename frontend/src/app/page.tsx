import Link from "next/link";
import { ArrowRight, Bot, CheckCircle2, Code2, Play, ShieldCheck, Sparkles, TerminalSquare, Zap } from "lucide-react";
import { getCourses, type Course, type CourseGroup } from "@/lib/content";
import { CourseCard } from "@/components/home/course-card";
import { CourseIcon } from "@/components/home/course-icon";
import { courseTheme } from "@/lib/course-theme";

const GROUPS: { key: CourseGroup; title: string; desc: string }[] = [
  { key: "career", title: "직무 트랙", desc: "하나의 직무를 처음부터 끝까지. 기술과 일하는 방식을 함께 배웁니다." },
  { key: "language", title: "프로그래밍 언어", desc: "기초 문법에서 현업 엔지니어 수준의 깊이까지." },
  { key: "ai", title: "AI 엔지니어링", desc: "원리를 직접 구현한 뒤 라이브러리와 프로덕션으로 확장합니다." },
  { key: "cs", title: "CS 기본기", desc: "왜 그렇게 설계됐는지를 설명하는 이론과 퀴즈." },
];

export default async function Home() {
  const courses = await getCourses();
  const lessons = courses.reduce((a, c) => a + c.lessonCount, 0);
  const hours = Math.round(courses.reduce((a, c) => a + c.minutes, 0) / 60);
  const byGroup = (g: CourseGroup): Course[] => courses.filter((c) => c.group === g);
  const agent = courseTheme("ai-agent");

  return (
    <main className="flex-1">
      <section className="relative overflow-hidden border-b border-border bg-grid">
        <div className="pointer-events-none absolute -top-40 left-1/2 h-[560px] w-[900px] -translate-x-1/2 rounded-full bg-[radial-gradient(closest-side,rgba(139,92,246,0.16),transparent)] blur-2xl" />
        <div className="pointer-events-none absolute top-24 -right-24 h-72 w-72 rounded-full bg-[radial-gradient(closest-side,rgba(244,63,94,0.13),transparent)] blur-2xl" />
        <div className="pointer-events-none absolute bottom-0 left-0 h-64 w-64 rounded-full bg-[radial-gradient(closest-side,rgba(14,165,233,0.12),transparent)] blur-2xl" />

        <div className="relative mx-auto grid max-w-6xl items-center gap-12 px-6 py-16 md:py-24 lg:grid-cols-[1.05fr_0.95fr]">
          <div>
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-border bg-surface/70 px-3 py-1.5 text-[11px] font-medium text-muted backdrop-blur">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-success opacity-60" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-success" />
              </span>
              무료 · 가입 없이 · 브라우저에서 바로 실행
            </div>

            <h1 className="max-w-3xl text-4xl leading-[1.12] font-bold tracking-[-0.035em] text-balance md:text-6xl">
              배우고, 실행하고,
              <br />
              <span className="text-gradient">채점받는</span> 프로그래밍.
            </h1>
            <p className="mt-6 max-w-2xl text-[16px] leading-relaxed text-muted md:text-[17px]">
              강의 옆에 진짜 IDE가 있습니다. 예제를 고쳐 실행하고, 과제를 풀면 자동으로 채점됩니다.
              Python·TypeScript·Rust·SQL·셸부터 AI Agent·RAG·CS까지, 설치 없이 한 흐름으로.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="#courses"
                className="group inline-flex items-center gap-2 rounded-xl bg-accent px-5 py-3 text-sm font-semibold text-accent-fg shadow-lg shadow-black/10 transition-transform hover:-translate-y-0.5"
              >
                코스 둘러보기
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              </Link>
              <Link
                href="/courses/ai-agent"
                className="inline-flex items-center gap-2 rounded-xl border border-border bg-surface/80 px-5 py-3 text-sm font-semibold backdrop-blur transition-colors hover:border-border-strong"
              >
                <Play className="h-4 w-4" />
                AI Agent 코스 시작
              </Link>
            </div>

            <dl className="mt-10 grid max-w-xl grid-cols-2 gap-x-8 gap-y-5 sm:grid-cols-4">
              {[
                [String(courses.length), "코스"],
                [String(lessons), "강의"],
                [`${hours}h+`, "학습 분량"],
                ["5", "실행 런타임"],
              ].map(([n, label]) => (
                <div key={label}>
                  <dd className="text-2xl font-bold tracking-tight tabular-nums md:text-[26px]">{n}</dd>
                  <dt className="mt-1 text-[11px] tracking-wide text-muted uppercase">{label}</dt>
                </div>
              ))}
            </dl>
          </div>

          <div className="relative mx-auto w-full max-w-lg lg:mx-0">
            <div className="absolute -inset-4 rounded-[2rem] bg-[radial-gradient(closest-side,rgba(139,92,246,0.18),transparent)] blur-2xl" />
            <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-[#0b0b10] shadow-2xl shadow-black/30">
              <div className="flex items-center gap-2 border-b border-white/10 px-4 py-3">
                <span className="h-2.5 w-2.5 rounded-full bg-[#ff5f57]" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#febc2e]" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#28c840]" />
                <div className="ml-3 flex items-center gap-4 text-[11px] text-white/50">
                  <span className="text-white/90">agent.py</span>
                  <span>main.ts</span>
                  <span>schema.sql</span>
                </div>
                <TerminalSquare className="ml-auto h-3.5 w-3.5 text-white/30" />
              </div>
              <div className="space-y-1.5 px-5 py-5 font-mono text-[12px] leading-relaxed text-white/80">
                <p><span className="text-[#c792ea]">from</span> langchain.agents <span className="text-[#c792ea]">import</span> create_agent</p>
                <p><span className="text-[#c792ea]">from</span> langgraph.checkpoint.memory <span className="text-[#c792ea]">import</span> InMemorySaver</p>
                <p className="pt-2"><span className="text-[#82aaff]">agent</span> = create_agent(</p>
                <p className="pl-4"><span className="text-[#f78c6c]">model</span>=<span className="text-[#c3e88d]">&quot;openai:gpt-5-mini&quot;</span>,</p>
                <p className="pl-4"><span className="text-[#f78c6c]">tools</span>=[search_orders, refund],</p>
                <p className="pl-4"><span className="text-[#f78c6c]">checkpointer</span>=InMemorySaver(),</p>
                <p>)</p>
                <p className="pt-2 text-white/40"># 실행</p>
                <p><span className="text-[#82aaff]">result</span> = agent.invoke({`{`}<span className="text-[#c3e88d]">&quot;messages&quot;</span>: [question]{`}`})</p>
              </div>
              <div className="flex items-center gap-2 border-t border-white/10 bg-white/[0.03] px-5 py-3 text-[11px] text-white/50">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#28c840]" />
                <span>실행 완료 · 도구 3회 · 2.1s</span>
                <span className="ml-auto inline-flex items-center gap-1.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#28c840]" /> Mock mode
                </span>
              </div>
            </div>

            <Link
              href="/courses/ai-agent"
              className="absolute -bottom-7 -left-4 flex items-center gap-3 rounded-2xl border bg-surface/95 px-4 py-3 shadow-xl backdrop-blur transition-transform hover:-translate-y-1 sm:-left-8"
              style={{ borderColor: agent.border }}
            >
              <span className="grid h-10 w-10 place-items-center rounded-xl" style={{ background: agent.soft }}>
                <CourseIcon slug="ai-agent" className="h-6 w-6" />
              </span>
              <span>
                <span className="flex items-center gap-1 text-[10px] font-semibold tracking-wide uppercase" style={{ color: agent.color }}>
                  <Sparkles className="h-3 w-3" /> New course
                </span>
                <span className="block text-sm font-semibold">AI Agent · 43강</span>
              </span>
            </Link>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-10">
        <div className="grid gap-3 sm:grid-cols-3">
          {[
            { icon: Code2, title: "진짜 IDE", desc: "Monaco 편집기에서 예제를 고치고 바로 실행합니다.", color: "#3178C6" },
            { icon: CheckCircle2, title: "자동 채점", desc: "과제를 풀면 check.py가 결과와 경계를 검증합니다.", color: "#10B981" },
            { icon: ShieldCheck, title: "격리 실행", desc: "비root·네트워크 격리 샌드박스에서 안전하게 돌아갑니다.", color: "#8B5CF6" },
          ].map((f) => (
            <div key={f.title} className="flex items-start gap-3 rounded-2xl border border-border bg-surface p-4">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl" style={{ background: `${f.color}18`, color: f.color }}>
                <f.icon className="h-4 w-4" />
              </span>
              <div>
                <h3 className="text-[13px] font-semibold">{f.title}</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-muted">{f.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <div id="courses" className="mx-auto max-w-6xl scroll-mt-20 space-y-16 px-6 py-10">
        <section className="relative overflow-hidden rounded-3xl border p-6 md:p-8" style={{ borderColor: agent.border, background: `linear-gradient(120deg, ${agent.soft}, transparent 55%), var(--surface)` }}>
          <div className="pointer-events-none absolute -top-24 -right-16 h-64 w-64 rounded-full blur-3xl" style={{ background: agent.glow }} />
          <div className="relative flex flex-col gap-5 md:flex-row md:items-center">
            <span className="grid h-16 w-16 shrink-0 place-items-center rounded-2xl border bg-surface" style={{ borderColor: agent.border }}>
              <CourseIcon slug="ai-agent" className="h-9 w-9" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 text-[11px] font-semibold tracking-wide uppercase" style={{ color: agent.color }}>
                <Bot className="h-3.5 w-3.5" /> New · AI Agent
              </div>
              <h2 className="mt-1 text-xl font-bold tracking-tight md:text-2xl">AgentLab의 43강을 그대로, 우리 런타임에서.</h2>
              <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-muted">
                ReAct 루프부터 LangGraph 상태·체크포인터·HITL·RAG·멀티 에이전트·배포까지. API 키가 없어도 결정적 Mock으로 끝까지 실행됩니다.
              </p>
            </div>
            <Link href="/courses/ai-agent" className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-accent-fg transition-transform hover:-translate-y-0.5">
              시작하기 <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </section>

        {GROUPS.map((g) => {
          const list = byGroup(g.key);
          if (!list.length) return null;
          return (
            <section key={g.key}>
              <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold tracking-tight md:text-2xl">{g.title}</h2>
                  <p className="mt-1 text-sm text-muted">{g.desc}</p>
                </div>
                <span className="rounded-full border border-border px-2.5 py-1 text-[11px] text-muted">{list.length}개 코스</span>
              </div>
              <div className={g.key === "cs" ? "grid gap-4 sm:grid-cols-2 lg:grid-cols-3" : "grid gap-4 md:grid-cols-2"}>
                {list.map((c) => (
                  <CourseCard
                    key={c.slug}
                    course={{
                      slug: c.slug,
                      title: c.title,
                      subtitle: c.subtitle,
                      tagline: c.tagline,
                      icon: c.icon,
                      level: c.level,
                      languages: c.languages,
                      lessonCount: c.lessonCount,
                      minutes: c.minutes,
                      lessonIds: c.modules.flatMap((m) => m.lessons.map((l) => l.id)),
                    }}
                    compact={g.key === "cs"}
                  />
                ))}
              </div>
            </section>
          );
        })}
      </div>

      <section className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col items-start gap-6 px-6 py-12 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-lg font-bold tracking-tight">오늘, 첫 강의를 실행해 보세요.</h2>
            <p className="mt-1 text-sm text-muted">가입도, 설치도, API 키도 필요 없습니다.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/courses/python/01-getting-started/01-hello-python" className="inline-flex items-center gap-2 rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-accent-fg">
              <Zap className="h-4 w-4" /> Python 시작
            </Link>
            <Link href="/courses/ai-agent/01-foundations/01-what-is-an-agent" className="inline-flex items-center gap-2 rounded-xl border border-border px-4 py-2.5 text-sm font-semibold">
              <Bot className="h-4 w-4" /> AI Agent 시작
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-6 py-8 text-xs leading-relaxed text-muted md:flex-row md:items-center md:justify-between">
          <p>학습 진도와 고친 코드는 이 브라우저에만 저장됩니다.</p>
          <p className="flex items-center gap-2">
            <ShieldCheck className="h-3.5 w-3.5" />
            실행 코드는 비root·네트워크 격리 샌드박스에서 돌아갑니다.
          </p>
        </div>
      </footer>
    </main>
  );
}
