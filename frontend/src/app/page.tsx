import { getCourses, type Course, type CourseGroup } from "@/lib/content";
import { CourseCard } from "@/components/home/course-card";

const GROUPS: { key: CourseGroup; title: string; desc: string }[] = [
  { key: "career", title: "직무 트랙", desc: "하나의 직무를 처음부터 끝까지. 필요한 기술과 일하는 방식을 함께 배웁니다." },
  { key: "language", title: "프로그래밍 언어", desc: "기초 문법에서 시작해 현업 엔지니어 수준의 깊이까지 갑니다." },
  { key: "ai", title: "AI 엔지니어링", desc: "원리를 직접 구현해 본 뒤 라이브러리를 씁니다." },
  { key: "cs", title: "CS 기본기", desc: "왜 그렇게 설계됐는지를 설명하는 이론 강의와 퀴즈." },
];

export default async function Home() {
  const courses = await getCourses();
  const lessons = courses.reduce((a, c) => a + c.lessonCount, 0);
  const hours = Math.round(courses.reduce((a, c) => a + c.minutes, 0) / 60);
  const byGroup = (g: CourseGroup): Course[] => courses.filter((c) => c.group === g);

  return (
    <main className="flex-1">
      <section className="border-b border-border">
        <div className="mx-auto max-w-6xl px-6 py-16 md:py-20">
          <p className="mb-4 font-mono text-xs tracking-wide text-muted uppercase">무료 · 가입 없이 바로 시작</p>
          <h1 className="max-w-3xl text-4xl leading-[1.2] font-bold tracking-tight text-balance md:text-5xl md:leading-[1.15]">
            읽고, <span className="hl">바로 실행하고</span>, 채점받으며 배우는 프로그래밍
          </h1>
          <p className="mt-5 max-w-2xl text-[17px] leading-relaxed text-muted">
            강의 옆에 IDE가 붙어 있습니다. 예제를 고쳐 실행해 보고, 과제를 풀면 자동으로 채점됩니다. Python·Rust·TypeScript·SQL·셸이 설치 없이 브라우저에서 돌아갑니다.
          </p>
          <dl className="mt-8 flex flex-wrap gap-x-10 gap-y-3 text-sm">
            {[
              [String(courses.length), "코스"],
              [String(lessons), "강의"],
              [`${hours}시간+`, "분량"],
            ].map(([n, label]) => (
              <div key={label} className="flex items-baseline gap-2">
                <dt className="order-2 text-muted">{label}</dt>
                <dd className="text-2xl font-bold tracking-tight tabular-nums">{n}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <div className="mx-auto max-w-6xl space-y-14 px-6 py-14">
        {GROUPS.map((g) => {
          const list = byGroup(g.key);
          if (!list.length) return null;
          return (
            <section key={g.key}>
              <div className="mb-5">
                <h2 className="text-xl font-bold tracking-tight">{g.title}</h2>
                <p className="mt-1 text-sm text-muted">{g.desc}</p>
              </div>
              <div className={g.key === "cs" ? "grid gap-4 sm:grid-cols-2 lg:grid-cols-3" : "grid gap-4 md:grid-cols-2"}>
                {list.map((c) => (
                  <CourseCard key={c.slug} course={{ slug: c.slug, title: c.title, subtitle: c.subtitle, tagline: c.tagline, icon: c.icon, level: c.level, languages: c.languages, lessonCount: c.lessonCount, minutes: c.minutes, lessonIds: c.modules.flatMap((m) => m.lessons.map((l) => l.id)) }} compact={g.key === "cs"} />
                ))}
              </div>
            </section>
          );
        })}
      </div>

      <footer className="border-t border-border">
        <div className="mx-auto max-w-6xl px-6 py-8 text-xs leading-relaxed text-muted">
          학습 진도와 고친 코드는 이 브라우저에만 저장됩니다. 실행한 코드는 격리된 샌드박스에서 돌아가며 외부 네트워크에 접근할 수 없습니다.
        </div>
      </footer>
    </main>
  );
}
