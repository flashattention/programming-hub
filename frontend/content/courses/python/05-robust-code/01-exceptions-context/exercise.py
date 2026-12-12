"""과제: 계좌 예외와 트랜잭션 컨텍스트 매니저를 완성하세요.

1) BankError(Exception)
2) InsufficientFunds(BankError)
   - __init__(balance, amount): 속성 저장, 메시지 구성
3) Account
   - __init__(balance=0)
   - deposit(amount): amount <= 0 이면 ValueError
   - withdraw(amount): amount <= 0 이면 ValueError,
     amount > balance 이면 InsufficientFunds
4) transaction(account) — @contextmanager
   - 진입 시 잔액 스냅샷
   - 예외가 나면 잔액을 스냅샷으로 복원하고 raise
   - 정상 종료면 그대로 커밋
5) parse_amount(raw) -> int
   - int(raw) 실패 시 ValueError를 원인으로 하는 BankError를 raise ... from으로 던짐

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from contextlib import contextmanager


class BankError(Exception):
    pass


class InsufficientFunds(BankError):
    def __init__(self, balance: int, amount: int):
        # TODO: 속성 저장 + super().__init__(메시지)
        super().__init__("잔액 부족")


class Account:
    def __init__(self, balance: int = 0):
        self.balance = balance

    def deposit(self, amount: int) -> None:
        # TODO
        pass

    def withdraw(self, amount: int) -> None:
        # TODO
        pass


@contextmanager
def transaction(account: Account):
    snapshot = account.balance
    # TODO: 예외 시 롤백
    yield account


def parse_amount(raw: str) -> int:
    # TODO: ValueError -> BankError (from)
    return int(raw)


if __name__ == "__main__":
    try:
        acc = Account(1000)
        acc.deposit(500)
        assert acc.balance == 1500, acc.balance
        acc.withdraw(300)
        assert acc.balance == 1200, acc.balance

        try:
            acc.withdraw(9999)
        except InsufficientFunds as e:
            assert e.balance == 1200, e.balance
            assert e.amount == 9999, e.amount
            assert "잔액" in str(e)
        else:
            raise AssertionError("잔액 부족은 InsufficientFunds여야 합니다")

        for bad in (0, -1):
            for fn in (lambda: acc.deposit(bad), lambda: acc.withdraw(bad)):
                try:
                    fn()
                except ValueError:
                    pass
                else:
                    raise AssertionError("0 이하 금액은 ValueError여야 합니다")

        before = acc.balance
        try:
            with transaction(acc) as tx:
                tx.withdraw(200)
                assert tx.balance == before - 200
                raise RuntimeError("중간 실패")
        except RuntimeError:
            pass
        assert acc.balance == before, f"롤백 실패: {acc.balance}"

        with transaction(acc) as tx:
            tx.withdraw(200)
        assert acc.balance == before - 200, "정상 종료는 커밋되어야 합니다"

        try:
            parse_amount("abc")
        except BankError as e:
            assert isinstance(e.__cause__, ValueError), "원인 예외가 보존되어야 합니다"
        else:
            raise AssertionError("잘못된 금액은 BankError여야 합니다")

        assert parse_amount("42") == 42

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
