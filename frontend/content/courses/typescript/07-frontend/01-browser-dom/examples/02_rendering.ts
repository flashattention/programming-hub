// 렌더링 파이프라인과 레이아웃 스래싱
// DOM 읽기와 쓰기를 번갈아 하면 브라우저가 매번 레이아웃을 다시 계산합니다.
// 여기서는 그 비용을 결정적으로 측정할 수 있게 작은 모델로 재현합니다.

type Box = {
  id: string;
  width: number;
  dirty: boolean;
  styleWidth: number;
};

class LayoutEngine {
  layoutPasses = 0;

  // 읽기: dirty 이면 레이아웃을 다시 계산합니다.
  readWidth(box: Box): number {
    if (box.dirty) {
      this.layoutPasses += 1;
      box.width = box.styleWidth;
      box.dirty = false;
    }
    return box.width;
  }

  // 쓰기: 스타일을 바꾸고 dirty 로 표시합니다. 다음 읽기에서 레이아웃이 발생합니다.
  writeWidth(box: Box, value: number): void {
    box.styleWidth = value;
    box.dirty = true;
  }
}

const boxes = Array.from({ length: 50 }, (_, index) => ({
  id: `card-${index}`,
  width: 100,
  dirty: false,
  styleWidth: 100,
}));

// 1. 읽기 → 쓰기 → 읽기 → 쓰기 (layout thrashing)
const engineA = new LayoutEngine();
for (const box of boxes) {
  const width = engineA.readWidth(box);
  engineA.writeWidth(box, width + 10);
}
console.log("교차 실행 레이아웃 횟수:", engineA.layoutPasses);

// 2. 모든 읽기를 먼저, 모든 쓰기를 나중에 (배치)
const engineB = new LayoutEngine();
const widths = boxes.map((box) => engineB.readWidth(box));
boxes.forEach((box, index) => {
  engineB.writeWidth(box, (widths[index] ?? 0) + 10);
});
console.log("배치 실행 레이아웃 횟수:", engineB.layoutPasses);

// 3. 브라우저 렌더링 단계: DOM → Style → Layout → Paint → Composite
const pipeline = ["DOM", "Style", "Layout", "Paint", "Composite"];
console.log("렌더링 파이프라인:", pipeline.join(" → "));

// 4. requestAnimationFrame 은 다음 프레임 직전에 콜백을 모읍니다.
//    Node 에는 rAF 가 없으므로, 프레임 경계에서 한 번만 실행되는 스케줄러로 흉내 냅니다.
type FrameTask = () => void;
class FrameScheduler {
  private queue: FrameTask[] = [];
  private scheduled = false;
  frames = 0;

  schedule(task: FrameTask): void {
    this.queue.push(task);
    if (this.scheduled) return;
    this.scheduled = true;
    queueMicrotask(() => {
      this.frames += 1;
      const tasks = this.queue;
      this.queue = [];
      this.scheduled = false;
      for (const run of tasks) run();
    });
  }
}

const scheduler = new FrameScheduler();
const order: string[] = [];
scheduler.schedule(() => order.push("read"));
scheduler.schedule(() => order.push("write"));
scheduler.schedule(() => order.push("measure"));
await Promise.resolve();
console.log("프레임 수:", scheduler.frames, "| 실행:", order.join(" → "));

export {};
