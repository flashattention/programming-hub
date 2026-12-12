"""정답: 스레드 안전한 계좌와 송금"""

from __future__ import annotations

import threading


class InsufficientFunds(Exception):
    def __init__(self, balance: int, amount: int) -> None:
        self.balance = balance
        self.amount = amount
        super().__init__(f"잔액 부족: 잔액 {balance}, 요청 {amount}")


class SafeAccount:
    def __init__(self, owner: str, balance: int = 0) -> None:
        self.owner = owner
        self._lock = threading.RLock()
        self._balance = balance

    @property
    def balance(self) -> int:
        with self._lock:
            return self._balance

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("입금액은 1 이상이어야 합니다")
        with self._lock:
            self._balance += amount

    def withdraw(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("출금액은 1 이상이어야 합니다")
        with self._lock:
            if self._balance < amount:
                raise InsufficientFunds(self._balance, amount)
            self._balance -= amount


def transfer(src: SafeAccount, dst: SafeAccount, amount: int) -> None:
    if src is dst:
        raise ValueError("같은 계좌로 송금할 수 없습니다")
    if amount <= 0:
        raise ValueError("송금액은 1 이상이어야 합니다")

    # id 순서로 락을 잡으면 두 스레드가 반대 방향으로 송금해도 교착이 없습니다.
    first, second = (src, dst) if id(src) < id(dst) else (dst, src)
    with first._lock:
        with second._lock:
            if src._balance < amount:
                raise InsufficientFunds(src._balance, amount)
            src._balance -= amount
            dst._balance += amount


def run_parallel(target, count: int) -> list[threading.Thread]:
    threads = [threading.Thread(target=target) for _ in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return threads


# ---- 자가 채점 ----------------------------------------------------------
if __name__ == "__main__":
    try:
        account = SafeAccount("kim", 100)
        assert account.balance == 100, "초기 잔액이 잘못되었습니다"

        account.deposit(50)
        assert account.balance == 150, "입금 후 잔액이 150 이어야 합니다"

        try:
            account.deposit(0)
        except ValueError:
            pass
        else:
            raise AssertionError("0 이하 입금은 ValueError 여야 합니다")

        try:
            account.withdraw(500)
        except InsufficientFunds as exc:
            assert exc.balance == 150 and exc.amount == 500, "예외에 잔액과 요청액이 담겨야 합니다"
        else:
            raise AssertionError("잔액보다 큰 출금은 InsufficientFunds 여야 합니다")
        assert account.balance == 150, "실패한 출금은 잔액을 바꾸지 않아야 합니다"

        account.withdraw(50)
        assert account.balance == 100

        shared = SafeAccount("lee", 0)

        def deposit_many() -> None:
            for _ in range(500):
                shared.deposit(1)

        threads = run_parallel(deposit_many, 8)
        assert len(threads) == 8, "스레드 8개를 반환해야 합니다"
        assert all(not t.is_alive() for t in threads), "run_parallel 은 모든 스레드를 join 해야 합니다"
        assert shared.balance == 4000, f"동시 입금 합계가 틀렸습니다: {shared.balance}"

        a = SafeAccount("a", 1000)
        b = SafeAccount("b", 1000)

        def a_to_b() -> None:
            for _ in range(100):
                transfer(a, b, 1)

        def b_to_a() -> None:
            for _ in range(100):
                transfer(b, a, 1)

        run_parallel(a_to_b, 1)
        run_parallel(b_to_a, 1)
        pair = [threading.Thread(target=a_to_b), threading.Thread(target=b_to_a)]
        for t in pair:
            t.start()
        for t in pair:
            t.join(timeout=10)
        assert all(not t.is_alive() for t in pair), "송금 스레드가 끝나지 않았습니다 (교착 의심)"
        assert a.balance + b.balance == 2000, "송금은 총액을 보존해야 합니다"
        assert a.balance > 0 and b.balance > 0

        try:
            transfer(a, a, 10)
        except ValueError:
            pass
        else:
            raise AssertionError("같은 계좌로의 송금은 ValueError 여야 합니다")

        try:
            transfer(a, b, 10_000)
        except InsufficientFunds:
            pass
        else:
            raise AssertionError("잔액보다 큰 송금은 InsufficientFunds 여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
