"""예제 3: robots.txt 확인과 주입 가능한 시계로 속도 제한 테스트"""

from urllib.robotparser import RobotFileParser

ROBOTS = [
    "User-agent: *",
    "Disallow: /admin/",
    "Crawl-delay: 1",
]

TARGETS = [
    "https://shop.example/products",
    "https://shop.example/admin/orders",
    "https://shop.example/products?page=2",
]


class RateLimiter:
    def __init__(self, min_interval: float, clock, sleep) -> None:
        self.min_interval = min_interval
        self.clock = clock
        self.sleep = sleep
        self.last_at: float | None = None
        self.waits: list[float] = []

    def wait(self) -> None:
        now = self.clock()
        if self.last_at is not None:
            delay = self.last_at + self.min_interval - now
            if delay > 0:
                self.waits.append(delay)
                self.sleep(delay)
                now += delay
        self.last_at = now


def main() -> None:
    parser = RobotFileParser()
    parser.parse(ROBOTS)

    for url in TARGETS:
        allowed = parser.can_fetch("hub-bot/1.0", url)
        print("허용" if allowed else "차단", url, "delay:", parser.crawl_delay("hub-bot/1.0"))

    now = [0.0]
    sleeps: list[float] = []
    limiter = RateLimiter(
        min_interval=1.0,
        clock=lambda: now[0],
        sleep=lambda seconds: (sleeps.append(seconds), now.__setitem__(0, now[0] + seconds)),
    )

    for _ in range(3):
        limiter.wait()

    print("대기 목록:", sleeps)
    assert sleeps == [1.0, 1.0]
    print("실제로 기다리지 않고 규칙만 검증했습니다.")


if __name__ == "__main__":
    main()
