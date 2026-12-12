import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Providers } from "@/components/providers";
import { Navbar } from "@/components/nav/navbar";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
const DESCRIPTION = "FDE, Claude, Python, Rust, TypeScript, RAG, NLP, CS 기본기를 무료로 배우는 곳. 모든 강의에 브라우저에서 바로 실행하는 IDE와 자동 채점 과제가 있습니다.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "Programming Hub — 실행하며 배우는 무료 프로그래밍 코스", template: "%s · Programming Hub" },
  description: DESCRIPTION,
  openGraph: { type: "website", siteName: "Programming Hub", locale: "ko_KR", url: "/", description: DESCRIPTION },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" suppressHydrationWarning className={`${geistSans.variable} ${geistMono.variable} h-full`}>
      <head>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
      </head>
      <body className="flex min-h-full flex-col">
        <Providers>
          <Navbar />
          <div className="flex min-h-0 flex-1 flex-col">{children}</div>
        </Providers>
      </body>
    </html>
  );
}
