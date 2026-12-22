"""Read tools only. Model output never becomes a SQL expression."""

from typing import Literal
from mcp.server.fastmcp import FastMCP
from sqlalchemy import text
from .db import engine, init, FIELDS

Scope = Literal["All", "East", "North", "South", "West"]
mcp = FastMCP("Operations ledger")
TOTALS = ", ".join(f"SUM({k}) AS {k}" for k in ["units", "express", *FIELDS])
MONTHLY = f"""SELECT month, {TOTALS} FROM orders
WHERE (:scope='All' OR region=:scope) GROUP BY month ORDER BY month"""
DETAIL = f"""SELECT region,product,CASE WHEN month<=45 THEN 3 ELSE 4 END AS quarter,
{TOTALS} FROM orders WHERE month BETWEEN 43 AND 48
AND (:scope='All' OR region=:scope)
GROUP BY region, product, CASE WHEN month<=45 THEN 3 ELSE 4 END
ORDER BY region, product, quarter"""


def query(sql, scope):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(sql), dict(scope=scope)).mappings()]


@mcp.tool()
def monthly(scope: Scope = "All") -> dict:
    """Get 48 monthly totals from January 2022 to December 2025 in rupees."""
    return {"rows": query(MONTHLY, scope)}


@mcp.tool()
def breakdown(scope: Scope = "All") -> dict:
    """Compare Q3 and Q4 2025 expense and sales totals by product and region."""
    return {"rows": query(DETAIL, scope)}


if __name__ == "__main__":
    init()
    mcp.run(transport="stdio")
