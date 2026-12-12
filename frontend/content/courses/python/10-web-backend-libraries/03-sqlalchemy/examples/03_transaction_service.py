"""예제 3: 세션 트랜잭션으로 송금을 원자적으로 처리하기"""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    balance_cents: Mapped[int]


def transfer(session: Session, from_id: int, to_id: int, amount: int) -> None:
    if amount <= 0:
        raise ValueError("송금액은 1 이상이어야 합니다")
    source = session.get(Account, from_id)
    target = session.get(Account, to_id)
    if source is None or target is None:
        raise LookupError("계좌를 찾을 수 없습니다")
    if source.balance_cents < amount:
        raise ValueError("잔액이 부족합니다")
    source.balance_cents -= amount
    target.balance_cents += amount


def balances(session: Session) -> list[tuple[str, int]]:
    return [(a.owner, a.balance_cents) for a in session.scalars(select(Account).order_by(Account.id))]


def main() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all(
            [
                Account(id=1, owner="김하늘", balance_cents=10000),
                Account(id=2, owner="이바다", balance_cents=5000),
            ]
        )
        session.commit()

    with Session(engine) as session:
        with session.begin():
            transfer(session, 1, 2, 2000)
        print("송금 성공:", balances(session))

    with Session(engine) as session:
        try:
            with session.begin():
                transfer(session, 1, 2, 99999)
        except ValueError as exc:
            print("송금 거부:", exc)
        print("롤백 후 잔액:", balances(session))


if __name__ == "__main__":
    main()
