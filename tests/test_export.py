import csv
from pathlib import Path
from zipfile import ZipFile

from scripts.export_orders import tables


def test_ledger_matches_generator():
    orders, quarters = tables()
    with ZipFile("data/orders.zip") as archive:
        assert archive.namelist() == ["orders.csv"]
        assert archive.read("orders.csv").decode() == orders
    assert len(orders.splitlines()) - 1 == 17280
    assert Path("data/quarterly.csv").read_text() == quarters


def test_published_profit_bridge():
    with open("data/quarterly.csv", newline="") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 64
    totals = []
    for quarter in ("3", "4"):
        batch = [r for r in rows if r["year"] == "2025" and r["quarter"] == quarter]
        assert len(batch) == 4
        for r in batch:
            revenue = int(r["gross"]) - int(r["discounts"]) - int(r["returns"])
            profit = revenue - sum(int(r[k]) for k in ("goods", "freight", "overhead"))
            assert (revenue, profit) == (int(r["revenue"]), int(r["profit"]))
        totals.append(sum(int(r["profit"]) for r in batch))
    assert totals == [7787008, 6618874]
