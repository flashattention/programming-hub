import "server-only";

import fs from "node:fs";
import path from "node:path";
import matter from "gray-matter";

const ROOT = path.join(process.cwd(), "content", "courses");

export type LessonMeta = {
  id: string; // "<course>/<module>/<lesson>"
  course: string;
  module: string;
  slug: string;
  title: string;
  summary: string;
  duration: number;
  level: string;
  tags: string[];
  requiresKey: boolean;
  objectives: string[];
  hasIde: boolean;
};

export type Module = {
  slug: string;
  index: number;
  title: string;
  description: string;
  icon: string;
  lessons: LessonMeta[];
};

export type CourseGroup = "career" | "language" | "ai" | "cs";

export type Course = {
  slug: string;
  title: string;
  subtitle: string;
  tagline: string;
  description: string;
  icon: string;
  group: CourseGroup;
  order: number;
  level: string;
  languages: string[];
  related: string[];
  modules: Module[];
  lessonCount: number;
  minutes: number;
};

export type QuizItem = { q: string; options: string[]; answer: number; explain?: string };

export type Lesson = LessonMeta & {
  body: string;
  files: Record<string, string>;
  quiz: QuizItem[];
  prev: LessonMeta | null;
  next: LessonMeta | null;
  moduleTitle: string;
  courseTitle: string;
};

const dirs = (p: string) =>
  fs.existsSync(p)
    ? fs
        .readdirSync(p, { withFileTypes: true })
        .filter((d) => d.isDirectory() && !d.name.startsWith(".") && !d.name.startsWith("_") && d.name !== "__pycache__")
        .map((d) => d.name)
        .sort()
    : [];

const readJson = <T,>(p: string, fallback: T): T => {
  try {
    return JSON.parse(fs.readFileSync(p, "utf8")) as T;
  } catch {
    return fallback;
  }
};

const prettify = (slug: string) => slug.replace(/^\d+-/, "").replace(/-/g, " ");

/** IDE 에 올릴 수 있는 파일 (백엔드 scripts/check_content.py 의 TEXT_EXT 와 같아야 한다) */
const TEXT_FILE = /\.(py|ts|tsx|mts|js|mjs|rs|sh|sql|txt|json|jsonl|md|toml|yaml|yml|csv|tsv|html|xml|css|env|ini|cfg|lock|log)$|(^|\/)(Dockerfile|Makefile|\.gitignore|\.env\.example)$/;
const SKIP = new Set(["lesson.md", "quiz.json"]);

function readFilesRecursive(dir: string, base = dir, out: Record<string, string> = {}) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (ent.name === "__pycache__" || ent.name === ".git" || ent.name === ".DS_Store" || ent.name === "node_modules") continue;
    const full = path.join(dir, ent.name);
    const rel = path.relative(base, full);
    if (ent.isDirectory()) readFilesRecursive(full, base, out);
    else if (TEXT_FILE.test(rel) && !SKIP.has(rel)) out[rel] = fs.readFileSync(full, "utf8");
  }
  return out;
}

function hasIdeFiles(dir: string): boolean {
  return fs.readdirSync(dir).some((n) => !SKIP.has(n) && n !== "__pycache__");
}

function lessonMeta(course: string, module: string, slug: string): LessonMeta | null {
  const dir = path.join(ROOT, course, module, slug);
  const file = path.join(dir, "lesson.md");
  if (!fs.existsSync(file)) return null;
  const { data } = matter(fs.readFileSync(file, "utf8"));
  return {
    id: `${course}/${module}/${slug}`,
    course,
    module,
    slug,
    title: data.title ?? prettify(slug),
    summary: data.summary ?? "",
    duration: Number(data.duration ?? 20),
    level: data.level ?? "초급",
    tags: data.tags ?? [],
    requiresKey: Boolean(data.requiresKey),
    objectives: data.objectives ?? [],
    hasIde: hasIdeFiles(dir),
  };
}

export async function getCourses(): Promise<Course[]> {
  "use cache";
  return dirs(ROOT)
    .map((c) => {
      const info = readJson(path.join(ROOT, c, "course.json"), {} as Partial<Course>);
      const modules = dirs(path.join(ROOT, c))
        .map((m, i) => {
          const mi = readJson(path.join(ROOT, c, m, "_module.json"), {} as Partial<Module>);
          return {
            slug: m,
            index: i + 1,
            title: mi.title ?? prettify(m),
            description: mi.description ?? "",
            icon: mi.icon ?? "book-open",
            lessons: dirs(path.join(ROOT, c, m))
              .map((l) => lessonMeta(c, m, l))
              .filter((x): x is LessonMeta => !!x),
          };
        })
        .filter((m) => m.lessons.length > 0);
      const lessons = modules.flatMap((m) => m.lessons);
      return {
        slug: c,
        title: info.title ?? prettify(c),
        subtitle: info.subtitle ?? "",
        tagline: info.tagline ?? "",
        description: info.description ?? "",
        icon: info.icon ?? "book-open",
        group: (info.group ?? "language") as CourseGroup,
        order: info.order ?? 99,
        level: info.level ?? "",
        languages: info.languages ?? [],
        related: info.related ?? [],
        modules,
        lessonCount: lessons.length,
        minutes: lessons.reduce((a, l) => a + l.duration, 0),
      };
    })
    .sort((a, b) => a.order - b.order);
}

export async function getCourse(slug: string): Promise<Course | null> {
  return (await getCourses()).find((c) => c.slug === slug) ?? null;
}

export async function getLesson(course: string, module: string, slug: string): Promise<Lesson | null> {
  "use cache";
  const meta = lessonMeta(course, module, slug);
  const c = await getCourse(course);
  if (!meta || !c) return null;
  const dir = path.join(ROOT, course, module, slug);
  const { content } = matter(fs.readFileSync(path.join(dir, "lesson.md"), "utf8"));
  const flat = c.modules.flatMap((m) => m.lessons);
  const idx = flat.findIndex((l) => l.id === meta.id);
  return {
    ...meta,
    body: content,
    files: readFilesRecursive(dir),
    quiz: readJson(path.join(dir, "quiz.json"), [] as QuizItem[]),
    prev: flat[idx - 1] ?? null,
    next: flat[idx + 1] ?? null,
    moduleTitle: c.modules.find((m) => m.slug === module)?.title ?? module,
    courseTitle: c.title,
  };
}
