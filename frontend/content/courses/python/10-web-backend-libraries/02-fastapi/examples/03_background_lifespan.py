"""예제 3: lifespan으로 자원을 준비하고 백그라운드 작업 실행하기"""

from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.testclient import TestClient

SENT: list[str] = []


def record_notification(order_id: str) -> None:
    SENT.append(order_id)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ready = True
    app.state.notifications = SENT
    yield
    app.state.ready = False


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health(request: Request) -> dict:
    return {"ready": request.app.state.ready}


@app.post("/orders/{order_id}/notify", status_code=202)
def notify(order_id: str, background: BackgroundTasks) -> dict:
    background.add_task(record_notification, order_id)
    return {"accepted": True, "order_id": order_id}


def main() -> None:
    # 컨텍스트 매니저로 열어야 lifespan 이 실행된다.
    with TestClient(app) as client:
        print("시작 상태:", client.get("/health").json())

        response = client.post("/orders/ORD-100/notify")
        print("접수:", response.status_code, response.json())
        print("백그라운드 실행 결과:", SENT)

        # 백그라운드 작업은 응답 전에 완료되므로 테스트에서 바로 확인할 수 있다.
        assert SENT == ["ORD-100"]

    print("종료 상태:", app.state.ready)


if __name__ == "__main__":
    main()
