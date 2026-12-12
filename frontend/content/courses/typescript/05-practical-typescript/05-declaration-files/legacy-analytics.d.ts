// 타입이 없는 레거시 분석 SDK 의 앰비언트 선언
declare var __BUILD_ID__: string;

declare module "legacy-analytics" {
  export type AnalyticsValue = string | number | boolean;

  export type AnalyticsEvent = {
    name: string;
    props: Record<string, AnalyticsValue>;
    timestamp?: number;
  };

  export function track(event: AnalyticsEvent): void;
  export function flush(): Promise<number>;
}
