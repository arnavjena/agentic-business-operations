"""Export the fixed example ledger without reading the user's database."""

import csv
from collections import defaultdict
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from app.analysis import total
from app.db import generate


def as_csv(rows):
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def tables():
    orders = list(generate())
    groups = defaultdict(list)
    for row in orders:
        offset = row["month"] - 1
        groups[(2022 + offset // 12, offset % 12 // 3 + 1, row["region"])].append(row)

    quarters = []
    for (year, quarter, region), group in sorted(groups.items()):
        quarters.append({
            "year": year,
            "quarter": quarter,
            "region": region,
            "orders": len(group),
            **total(group),
        })
    return as_csv(orders), as_csv(quarters)


def export(directory=Path("data")):
    directory.mkdir(exist_ok=True, parents=True)
    orders, quarters = tables()
    # A fixed file timestamp keeps the archive independent of the time of export.
    with ZipFile(directory / "orders.zip", "w") as archive:
        archive.writestr(ZipInfo("orders.csv"), orders, compress_type=ZIP_DEFLATED)
    (directory / "quarterly.csv").write_bytes(quarters.encode("utf-8"))


if __name__ == "__main__":
    export()
