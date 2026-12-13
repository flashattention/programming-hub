import { courseTheme } from "@/lib/course-theme";

type Props = { slug: string; className?: string };

/** 코스별 브랜드/개념 아이콘. 외부 아이콘 패키지 없이 인라인 SVG로 렌더한다. */
export function CourseIcon({ slug, className = "h-6 w-6" }: Props) {
  const t = courseTheme(slug);

  switch (slug) {
    case "python":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path
            d="M11.8 2.2c-2.6 0-4.4 1.4-4.4 3.8v2.6h5v1.2H5.2C2.9 9.8 1.5 11.6 1.5 14s1.4 4.1 3.7 4.1h1.9v-2.5c0-2.2 1.7-3.7 3.9-3.7h4.3c2.1 0 3.6-1.5 3.6-3.6V6c0-2.4-1.8-3.8-4.4-3.8h-2.7z"
            fill="#3776AB"
          />
          <path
            d="M12.2 21.8c2.6 0 4.4-1.4 4.4-3.8v-2.6h-5v-1.2h7.2c2.3 0 3.7-1.8 3.7-4.2s-1.4-4.1-3.7-4.1h-1.9v2.5c0 2.2-1.7 3.7-3.9 3.7H9.7c-2.1 0-3.6 1.5-3.6 3.6V18c0 2.4 1.8 3.8 4.4 3.8h1.7z"
            fill="#FFD43B"
          />
          <circle cx="8.1" cy="5.7" r="1.05" fill="#fff" />
          <circle cx="15.9" cy="18.3" r="1.05" fill="#1f2937" />
        </svg>
      );
    case "typescript":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <rect x="2" y="2" width="20" height="20" rx="4.2" fill="#3178C6" />
          <text x="12" y="16.7" textAnchor="middle" fontSize="11.5" fontWeight="800" fill="#fff" fontFamily="system-ui, sans-serif">
            TS
          </text>
        </svg>
      );
    case "rust":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <g stroke="#CE422B" strokeWidth="2.1" strokeLinecap="round">
            <path d="M12 1.8v2.1M12 20.1v2.1M1.8 12h2.1M20.1 12h2.1M4.8 4.8l1.5 1.5M17.7 17.7l1.5 1.5M19.2 4.8l-1.5 1.5M6.3 17.7l-1.5 1.5" />
          </g>
          <circle cx="12" cy="12" r="7.2" fill="none" stroke="#CE422B" strokeWidth="2.2" />
          <circle cx="12" cy="12" r="5.1" fill="#CE422B" />
          <text x="12" y="15.4" textAnchor="middle" fontSize="7.6" fontWeight="800" fill="#fff" fontFamily="system-ui, sans-serif">
            R
          </text>
        </svg>
      );
    case "claude":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <g stroke="#D97757" strokeWidth="2.2" strokeLinecap="round">
            <path d="M12 2.6v5.2M12 16.2v5.2M2.6 12h5.2M16.2 12h5.2" />
            <path d="M5.4 5.4l3.1 3.1M15.5 15.5l3.1 3.1M18.6 5.4l-3.1 3.1M8.5 15.5l-3.1 3.1" />
          </g>
          <circle cx="12" cy="12" r="2.1" fill="#D97757" />
        </svg>
      );
    case "ai-agent":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path d="M12 2.4v3" stroke={t.color} strokeWidth="2" strokeLinecap="round" />
          <circle cx="12" cy="2.2" r="1.2" fill={t.color} />
          <rect x="4" y="5.4" width="16" height="13.4" rx="4" fill={t.soft} stroke={t.color} strokeWidth="1.8" />
          <circle cx="9" cy="11.3" r="1.5" fill={t.color} />
          <circle cx="15" cy="11.3" r="1.5" fill={t.color} />
          <path d="M8.7 15.2c.9.8 2 1.2 3.3 1.2s2.4-.4 3.3-1.2" stroke={t.color} strokeWidth="1.8" strokeLinecap="round" fill="none" />
        </svg>
      );
    case "nlp":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path d="M4 4.8h16a2 2 0 0 1 2 2v9.4a2 2 0 0 1-2 2H9.2L4 21.4v-3.2a2 2 0 0 1-2-2V6.8a2 2 0 0 1 2-2z" fill={t.soft} stroke={t.color} strokeWidth="1.8" strokeLinejoin="round" />
          <path d="M7 9h10M7 12.3h7M7 15.6h4" stroke={t.color} strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      );
    case "rag":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <ellipse cx="10" cy="5.4" rx="6.6" ry="2.6" fill={t.soft} stroke={t.color} strokeWidth="1.8" />
          <path d="M3.4 5.4v6.2c0 1.5 3 2.7 6.6 2.7 1.1 0 2.2-.1 3.1-.4M16.6 5.4v3.1" stroke={t.color} strokeWidth="1.8" strokeLinecap="round" fill="none" />
          <path d="M3.4 11.6v6.2c0 1.5 3 2.7 6.6 2.7" stroke={t.color} strokeWidth="1.8" strokeLinecap="round" fill="none" />
          <circle cx="17.2" cy="15.4" r="3.2" fill="none" stroke={t.color} strokeWidth="2" />
          <path d="M19.6 17.8l2.2 2.2" stroke={t.color} strokeWidth="2" strokeLinecap="round" />
        </svg>
      );
    case "fde":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path d="M14.8 4.2c2.6-1.1 6 .2 5 3.9-.6 2.2-2.2 4.5-4.2 6.5l-2.2-2.2c2-2 4.3-3.6 6.5-4.2" fill={t.soft} stroke={t.color} strokeWidth="1.7" strokeLinejoin="round" />
          <path d="M8.2 10.8l5 5-2.1 3.1-2.6-2.6-2.6-2.6 2.3-2.9z" fill={t.soft} stroke={t.color} strokeWidth="1.7" strokeLinejoin="round" />
          <circle cx="15.6" cy="7.9" r="1.2" fill={t.color} />
        </svg>
      );
    case "cs-network":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <g stroke={t.color} strokeWidth="1.7" fill="none">
            <path d="M5 6l7 6 7-6M5 18l7-6 7 6M5 6v12M19 6v12" />
          </g>
          <circle cx="5" cy="6" r="2.2" fill={t.color} />
          <circle cx="19" cy="6" r="2.2" fill={t.color} />
          <circle cx="5" cy="18" r="2.2" fill={t.color} />
          <circle cx="19" cy="18" r="2.2" fill={t.color} />
          <circle cx="12" cy="12" r="2.4" fill={t.soft} stroke={t.color} strokeWidth="1.7" />
        </svg>
      );
    case "cs-db":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <ellipse cx="12" cy="5.6" rx="7.2" ry="3" fill={t.soft} stroke={t.color} strokeWidth="1.8" />
          <path d="M4.8 5.6v6.2c0 1.7 3.2 3 7.2 3s7.2-1.3 7.2-3V5.6M4.8 11.8V18c0 1.7 3.2 3 7.2 3s7.2-1.3 7.2-3v-6.2" fill="none" stroke={t.color} strokeWidth="1.8" />
        </svg>
      );
    case "cs-os":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <rect x="3" y="4.5" width="18" height="15" rx="2.6" fill={t.soft} stroke={t.color} strokeWidth="1.8" />
          <path d="M7 9l3 3-3 3M12.5 15h4.5" stroke={t.color} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" fill="none" />
        </svg>
      );
    case "cs-ds":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <rect x="4" y="4" width="7" height="7" rx="1.8" fill={t.color} />
          <rect x="13" y="4" width="7" height="7" rx="1.8" fill={t.soft} stroke={t.color} strokeWidth="1.7" />
          <rect x="4" y="13" width="7" height="7" rx="1.8" fill={t.soft} stroke={t.color} strokeWidth="1.7" />
          <rect x="13" y="13" width="7" height="7" rx="1.8" fill={t.color} />
        </svg>
      );
    case "cs-algo":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path d="M8 3.5c-2 0-2.4 1.2-2.4 3v3.2c0 1.4-.7 2.3-2.1 2.3 1.4 0 2.1.9 2.1 2.3v3.2c0 1.8.4 3 2.4 3M16 3.5c2 0 2.4 1.2 2.4 3v3.2c0 1.4.7 2.3 2.1 2.3-1.4 0-2.1.9-2.1 2.3v3.2c0 1.8-.4 3-2.4 3" fill="none" stroke={t.color} strokeWidth="1.9" strokeLinecap="round" />
          <circle cx="12" cy="12" r="1.5" fill={t.color} />
        </svg>
      );
    case "cs-arch":
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <rect x="6.5" y="6.5" width="11" height="11" rx="2" fill={t.soft} stroke={t.color} strokeWidth="1.8" />
          <rect x="10" y="10" width="4" height="4" rx="1" fill={t.color} />
          <path d="M9 3v3.5M12 3v3.5M15 3v3.5M9 17.5V21M12 17.5V21M15 17.5V21M3 9h3.5M3 12h3.5M3 15h3.5M17.5 9H21M17.5 12H21M17.5 15H21" stroke={t.color} strokeWidth="1.7" strokeLinecap="round" />
        </svg>
      );
    default:
      return (
        <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
          <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5v-16z" fill={t.soft} stroke={t.color} strokeWidth="1.8" strokeLinejoin="round" />
          <path d="M8 7h8M8 10.5h6M8 14h4" stroke={t.color} strokeWidth="1.7" strokeLinecap="round" />
        </svg>
      );
  }
}
