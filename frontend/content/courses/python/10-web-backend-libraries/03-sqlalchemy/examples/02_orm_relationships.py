"""예제 2: 지연 로딩의 N+1과 selectinload의 쿼리 수 비교"""

from sqlalchemy import ForeignKey, create_engine, event, select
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


def count_queries(engine) -> dict:
    state = {"n": 0}

    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        state["n"] += 1

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    return state


def main() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        alice = Customer(name="김하늘")
        bob = Customer(name="이바다")
        session.add_all([alice, bob])
        session.flush()
        session.add_all(
            [
                Order(customer_id=alice.id, amount_cents=12000),
                Order(customer_id=alice.id, amount_cents=8000),
                Order(customer_id=bob.id, amount_cents=5000),
            ]
        )
        session.commit()

    counter = count_queries(engine)

    with Session(engine) as session:
        customers = session.scalars(select(Customer).order_by(Customer.id)).all()
        print("지연 로딩: 목록 조회 후 쿼리 수 =", counter["n"])
        totals = [(c.name, sum(o.amount_cents for o in c.orders)) for c in customers]
        print("지연 로딩: 관계 접근 후 쿼리 수 =", counter["n"], totals)

    counter["n"] = 0
    with Session(engine) as session:
        stmt = select(Customer).options(selectinload(Customer.orders)).order_by(Customer.id)
        customers = session.scalars(stmt).all()
        totals = [(c.name, sum(o.amount_cents for o in c.orders)) for c in customers]
        print("selectinload: 쿼리 수 =", counter["n"], totals)


if __name__ == "__main__":
    main()
