import Link from "next/link";

export default function NotFound() {
  return (
    <main className="grid flex-1 place-items-center px-6 py-24 text-center">
      <div>
        <p className="font-mono text-sm text-muted">404</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight">페이지를 찾을 수 없습니다</h1>
        <p className="mt-3 text-muted">주소가 바뀌었거나 아직 준비 중인 강의입니다.</p>
        <Link href="/" className="mt-8 inline-block rounded-xl bg-accent px-4 py-2 text-sm font-semibold text-accent-fg">
          코스 목록으로
        </Link>
      </div>
    </main>
  );
}
