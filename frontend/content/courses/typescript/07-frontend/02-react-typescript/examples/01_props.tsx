// React 컴포넌트 props 타이핑과 서버 렌더링
import React, { type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";

// 1. 기본 props. optional 은 ? 로, children 은 ReactNode 로 받습니다.
type CardProps = {
  title: string;
  subtitle?: string;
  children?: ReactNode;
};

function Card({ title, subtitle, children }: CardProps) {
  return (
    <article className="card">
      <h2>{title}</h2>
      {subtitle ? <p>{subtitle}</p> : null}
      {children}
    </article>
  );
}

// 2. 판별 유니온 props: variant 에 따라 필수 필드가 달라집니다.
type AlertProps =
  | { variant: "success"; message: string }
  | { variant: "error"; message: string; retry: () => void };

function Alert(props: AlertProps) {
  if (props.variant === "error") {
    return (
      <div role="alert" data-variant="error">
        {props.message}
        <button type="button" onClick={props.retry}>다시 시도</button>
      </div>
    );
  }
  return <div role="status" data-variant="success">{props.message}</div>;
}

// 3. 제네릭 컴포넌트: items 의 타입이 keyOf·renderItem 으로 이어집니다.
type ListProps<T> = {
  items: T[];
  keyOf: (item: T) => string;
  renderItem: (item: T) => ReactNode;
  empty?: ReactNode;
};

function List<T>({ items, keyOf, renderItem, empty }: ListProps<T>) {
  if (items.length === 0) return <>{empty ?? "항목이 없습니다"}</>;
  return <ul>{items.map((item) => <li key={keyOf(item)}>{renderItem(item)}</li>)}</ul>;
}

type Order = { id: string; amount: number };

const orders: Order[] = [
  { id: "A-1001", amount: 36000 },
  { id: "A-1002", amount: 12500 },
];

const html = renderToStaticMarkup(
  <main>
    <Card title="이번 주 주문" subtitle="결제 완료 기준">
      <List
        items={orders}
        keyOf={(order) => order.id}
        renderItem={(order) => `${order.id} · ${order.amount.toLocaleString("ko-KR")}원`}
      />
    </Card>
    <Alert variant="success" message="저장되었습니다" />
    <Alert variant="error" message="저장에 실패했습니다" retry={() => {}} />
  </main>,
);

console.log(html);

// 4. 컴포넌트의 반환 타입은 ReactNode 입니다. JSX.Element 로 좁히지 않아도 됩니다.
function Badge({ label }: { label: string }): ReactNode {
  return <span className="badge">{label}</span>;
}
console.log(renderToStaticMarkup(<Badge label="신규" />));

// 5. 잘못된 props 는 컴파일에서 막힙니다.
// @ts-expect-error error variant 는 retry 가 필수입니다
const invalid = <Alert variant="error" message="실패" />;
void invalid;
