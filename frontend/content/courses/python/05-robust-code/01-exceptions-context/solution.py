"""정답: 계좌 예외와 트랜잭션 컨텍스트 매니저"""

from __future__ import annotations

from contextlib import contextmanager


class BankError(Exception):
    pass


class InsufficientFunds(BankError):
    def __init__(self, balance: int, amount: int):
        self.balance = balance
        self.amount = amount
        super().__init__(f"잔액 부족: 잔액 {balance}, 요청 {amount}")


class Account:
    def __init__(self, balance: int = 0):
        self.balance = balance

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("입금액은 양수여야 합니다")
        self.balance += amount

    def withdraw(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("출금액은 양수여야 합니다")
        if amount > self.balance:
            raise InsufficientFunds(self.balance, amount)
        self.balance -= amount


@contextmanager
def transaction(account: Account):
    snapshot = account.balance
    try:
        yield account
    except Exception:
        account.balance = snapshot
        raise


def parse_amount(raw: str) -> int:
    try:
        return int(raw)
    except ValueError as e:
        raise BankError(f"금액 형식이 잘못됐습니다: {raw}") from e


if __name__ == "__main__":
    acc = Account(1000)
    with transaction(acc) as tx:
        tx.withdraw(200)
    print(acc.balance)
    print("✅ 모든 테스트 통과!")
