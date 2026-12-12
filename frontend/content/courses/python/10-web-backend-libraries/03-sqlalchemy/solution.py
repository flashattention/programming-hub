"""정답: SQLAlchemy 저장소 계층"""

from __future__ import annotations

from sqlalchemy import ForeignKey, create_engine, event, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload, Session
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    orders: Mapped[list["Order"]] = relationship(back_populates="customer")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    amount_cents: Mapped[int]
    customer: Mapped[Customer] = relationship(back_populates="orders")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    balance_cents: Mapped[int]


def make_engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        customers = [Customer(name="김하늘"), Customer(name="이바다"), Customer(name="박달")]
        session.add_all(customers)
        session.flush()
        session.add_all(
            [
                Order(customer_id=customers[0].id, amount_cents=12000),
                Order(customer_id=customers[0].id, amount_cents=8000),
                Order(customer_id=customers[1].id, amount_cents=5000),
                Order(customer_id=customers[2].id, amount_cents=15000),
            ]
        )
        session.add_all(
            [
                Account(id=1, owner="김하늘", balance_cents=10000),
                Account(id=2, owner="이바다", balance_cents=5000),
            ]
        )
        session.commit()
    return engine


def top_customers(session: Session, min_total: int = 0) -> list[tuple[str, int]]:
    total = func.sum(Order.amount_cents).label("total")
    stmt = (
        select(Customer.name, total)
        .join(Order, Order.customer_id == Customer.id)
        .group_by(Customer.id, Customer.name)
        .having(func.sum(Order.amount_cents) >= min_total)
        .order_by(total.desc(), Customer.id)
    )
    return [(name, int(amount)) for name, amount in session.execute(stmt)]


def load_customers_with_orders(session: Session) -> list[Customer]:
    stmt = (
        select(Customer)
        .options(selectinload(Customer.orders))
        .order_by(Customer.id)
    )
    return list(session.scalars(stmt))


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


if __name__ == "__main__":
    try:
        engine = make_engine()
        statements = {"n": 0}

        def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            statements["n"] += 1

        event.listen(engine, "before_cursor_execute", before_cursor_execute)

        with Session(engine) as session:
            customers = load_customers_with_orders(session)
            totals = [(c.name, sum(o.amount_cents for o in c.orders)) for c in customers]
            assert len(customers) == 3, f"고객은 3명이어야 합니다: {len(customers)}"
            assert statements["n"] <= 2, (
                f"관계를 미리 로딩해야 합니다. 현재 쿼리 수: {statements['n']}"
            )
            assert totals == [("김하늘", 20000), ("이바다", 5000), ("박달", 15000)], (
                f"고객별 합계가 다릅니다: {totals}"
            )

        event.remove(engine, "before_cursor_execute", before_cursor_execute)

        with Session(engine) as session:
            top = top_customers(session, min_total=10000)
            assert top == [("김하늘", 20000), ("박달", 15000)], (
                f"합계 1만 이상 고객이 다릅니다: {top}"
            )

        with Session(engine) as session:
            with session.begin():
                transfer(session, 1, 2, 2000)
            balances = {a.id: a.balance_cents for a in session.scalars(select(Account))}
            assert balances == {1: 8000, 2: 7000}, f"송금 결과가 다릅니다: {balances}"

        with Session(engine) as session:
            try:
                with session.begin():
                    transfer(session, 1, 2, 99999)
            except ValueError:
                pass
            else:
                raise AssertionError("잔액 부족은 ValueError여야 합니다")
            balances = {a.id: a.balance_cents for a in session.scalars(select(Account))}
            assert balances == {1: 8000, 2: 7000}, f"실패한 송금이 반영됐습니다: {balances}"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
