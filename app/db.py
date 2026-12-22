"""Local demonstration ledger. All amounts are whole Indian rupees."""

import os
from random import Random
from sqlalchemy import (
    create_engine,
    text,
    MetaData,
    Table,
    Column,
    String,
    Integer,
    Text,
)

engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///operations.db"), pool_pre_ping=True
)
meta = MetaData()
REGIONS = ["East", "North", "South", "West"]
PRODUCTS = ["Fans", "Kettles", "Mixers"]
COSTS = ["goods", "discounts", "freight", "returns", "overhead"]
FIELDS = ["gross", *COSTS]
orders = Table(
    "orders",
    meta,
    Column("id", Integer, primary_key=True),
    Column("month", Integer),
    Column("region", String(10)),
    Column("product", String(15)),
    Column("units", Integer),
    Column("express", Integer),
    *[Column(k, Integer, nullable=False) for k in FIELDS],
)
cases = Table(
    "cases",
    meta,
    Column("id", String(40), primary_key=True),
    Column("state", String(20)),
    Column("payload", Text),
    Column("created", String(40)),
)
tickets = Table(
    "tickets",
    meta,
    Column("case_id", String(40), primary_key=True),
    Column("owner", String(60)),
    Column("task", Text),
    Column("created", String(40)),
)
events = Table(
    "events",
    meta,
    Column("id", Integer, primary_key=True),
    Column("case_id", String(40)),
    Column("event", String(40)),
    Column("at", String(40)),
    Column("actor", String(20)),
)


def generate():
    rng = Random(47)
    i = 0
    for month in range(1, 49):
        for region in REGIONS:
            for product, price in zip(PRODUCTS, [2200, 1350, 2750]):
                for _ in range(30):
                    i += 1
                    units = max(
                        1,
                        round(
                            rng.randint(4, 20)
                            * (1 + month * 0.004)
                            * [
                                1,
                                0.99,
                                1.02,
                                1.1,
                                1.13,
                                1.04,
                                1,
                                1.08,
                                1.14,
                                1.19,
                                1.13,
                                1.09,
                            ][(month - 1) % 12]
                        ),
                    )
                    gross = price * units
                    shock = month > 45
                    rush = rng.random() < (0.90 if shock and region == "West" else 0.09)
                    discount = rng.randint(3, 7) + (
                        8 if shock and product == "Kettles" else 0
                    )
                    yield dict(
                        id=i,
                        month=month,
                        region=region,
                        product=product,
                        units=units,
                        express=int(rush),
                        gross=gross,
                        goods=gross * 58 // 100,
                        discounts=gross * discount // 100,
                        freight=units * (72 + 310 * int(rush)),
                        returns=price
                        * int(
                            rng.random()
                            < (0.38 if shock and region == "South" else 0.10)
                        ),
                        overhead=2450 + month * 8,
                    )


def init():
    meta.create_all(engine)
    with engine.begin() as c:
        if engine.dialect.name == "postgresql":
            c.execute(text("LOCK TABLE orders IN SHARE ROW EXCLUSIVE MODE"))
        if not c.execute(text("SELECT count(*) FROM orders")).scalar():
            c.execute(orders.insert(), list(generate()))
