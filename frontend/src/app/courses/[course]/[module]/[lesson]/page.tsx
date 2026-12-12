import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getCourse, getCourses, getLesson } from "@/lib/content";
import { LessonView } from "@/components/learn/lesson-view";

export async function generateStaticParams() {
  const courses = await getCourses();
  return courses.flatMap((c) => c.modules.flatMap((m) => m.lessons.map((l) => ({ course: c.slug, module: m.slug, lesson: l.slug }))));
}

export async function generateMetadata(props: PageProps<"/courses/[course]/[module]/[lesson]">): Promise<Metadata> {
  const { course, module, lesson } = await props.params;
  const data = await getLesson(course, module, lesson);
  return { title: data ? `${data.title} · ${data.courseTitle}` : "강의", description: data?.summary };
}

export default async function LessonPage(props: PageProps<"/courses/[course]/[module]/[lesson]">) {
  const { course, module, lesson } = await props.params;
  const [data, c] = await Promise.all([getLesson(course, module, lesson), getCourse(course)]);
  if (!data || !c) notFound();
  // 목차에는 강의 메타데이터만 넘긴다 (본문·파일은 현재 강의 것만)
  return <LessonView lesson={data} course={c} />;
}
