export type CourseTheme = {
  color: string;
  soft: string;
  border: string;
  glow: string;
  label: string;
};

const THEMES: Record<string, CourseTheme> = {
  fde: { color: "#F43F5E", soft: "rgba(244,63,94,0.12)", border: "rgba(244,63,94,0.28)", glow: "rgba(244,63,94,0.18)", label: "Career" },
  claude: { color: "#D97757", soft: "rgba(217,119,87,0.13)", border: "rgba(217,119,87,0.30)", glow: "rgba(217,119,87,0.18)", label: "Career" },
  python: { color: "#3776AB", soft: "rgba(55,118,171,0.12)", border: "rgba(55,118,171,0.30)", glow: "rgba(255,212,59,0.20)", label: "Language" },
  rust: { color: "#CE422B", soft: "rgba(206,66,43,0.12)", border: "rgba(206,66,43,0.28)", glow: "rgba(206,66,43,0.16)", label: "Language" },
  typescript: { color: "#3178C6", soft: "rgba(49,120,198,0.12)", border: "rgba(49,120,198,0.30)", glow: "rgba(49,120,198,0.18)", label: "Language" },
  nlp: { color: "#F59E0B", soft: "rgba(245,158,11,0.13)", border: "rgba(245,158,11,0.30)", glow: "rgba(245,158,11,0.18)", label: "AI" },
  rag: { color: "#10B981", soft: "rgba(16,185,129,0.12)", border: "rgba(16,185,129,0.30)", glow: "rgba(16,185,129,0.18)", label: "AI" },
  "ai-agent": { color: "#8B5CF6", soft: "rgba(139,92,246,0.13)", border: "rgba(139,92,246,0.32)", glow: "rgba(139,92,246,0.20)", label: "AI" },
  "cs-network": { color: "#0EA5E9", soft: "rgba(14,165,233,0.12)", border: "rgba(14,165,233,0.28)", glow: "rgba(14,165,233,0.16)", label: "CS" },
  "cs-db": { color: "#6366F1", soft: "rgba(99,102,241,0.12)", border: "rgba(99,102,241,0.28)", glow: "rgba(99,102,241,0.16)", label: "CS" },
  "cs-os": { color: "#64748B", soft: "rgba(100,116,139,0.13)", border: "rgba(100,116,139,0.30)", glow: "rgba(100,116,139,0.16)", label: "CS" },
  "cs-ds": { color: "#06B6D4", soft: "rgba(6,182,212,0.12)", border: "rgba(6,182,212,0.28)", glow: "rgba(6,182,212,0.16)", label: "CS" },
  "cs-algo": { color: "#F97316", soft: "rgba(249,115,22,0.13)", border: "rgba(249,115,22,0.30)", glow: "rgba(249,115,22,0.18)", label: "CS" },
  "cs-arch": { color: "#84CC16", soft: "rgba(132,204,22,0.13)", border: "rgba(132,204,22,0.30)", glow: "rgba(132,204,22,0.16)", label: "CS" },
};

const FALLBACK: CourseTheme = {
  color: "#8B5CF6",
  soft: "rgba(139,92,246,0.12)",
  border: "rgba(139,92,246,0.28)",
  glow: "rgba(139,92,246,0.18)",
  label: "Course",
};

export function courseTheme(slug: string): CourseTheme {
  return THEMES[slug] ?? FALLBACK;
}
