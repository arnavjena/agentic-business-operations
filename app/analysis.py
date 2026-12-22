"""Accounting identities, operating-rate diagnostics and honest forecast tests."""

from .db import FIELDS, REGIONS, PRODUCTS


def total(rows):
    d = {k: sum(row[k] for row in rows) for k in ["units", "express", *FIELDS]}
    d["revenue"] = d["gross"] - d["discounts"] - d["returns"]
    d["profit"] = d["revenue"] - d["goods"] - d["freight"] - d["overhead"]
    if d["revenue"] <= 0 or d["units"] <= 0:
        raise ValueError("Incomplete operating ledger")
    d["margin"] = round(100 * d["profit"] / d["revenue"], 2)
    return d


def bridge(rows):
    if [r["month"] for r in rows] != list(range(1, 49)):
        raise ValueError("Expected 48 distinct months")
    old, new = total(rows[-6:-3]), total(rows[-3:])
    changes = {k: (new[k] - old[k]) * (1 if k == "gross" else -1) for k in FIELDS}
    if sum(changes.values()) != new["profit"] - old["profit"]:
        raise ValueError("Change does not reconcile")
    return dict(old=old, new=new, changes=changes)


def forecast(rows):
    # Compare one-quarter persistence and a same-quarter-last-year baseline.
    y = [total(rows[i : i + 3])["profit"] for i in range(0, 48, 3)]

    def error(lag, ends):
        return round(sum(abs(y[i] - y[i - lag]) for i in ends) / len(ends))

    errors = {k: error(k, range(4, 12)) for k in (1, 4)}
    lag = min(errors, key=errors.get)
    return dict(
        quarterly=y,
        next=y[-lag],
        lag=lag,
        selection_mae=errors,
        holdout_mae=error(lag, range(12, 16)),
        check=[dict(actual=y[i], prediction=y[i - lag]) for i in range(12, 16)],
    )


def pressure(old, new, key):
    # Extra cost if current volume was charged the current rather than prior rate.
    base = "units" if key == "freight" else "gross"
    return round(new[key] - old[key] * new[base] / old[base])


PLAYBOOK = {
    "freight": (
        "Logistics",
        "Audit express shipments. Test standard delivery on non-urgent orders and monitor late arrivals.",
    ),
    "discounts": (
        "Sales",
        "Review discount exceptions. Test a smaller voucher and track orders lost.",
    ),
    "returns": (
        "Quality",
        "Sample returned units and inspect packaging before changing the returns policy.",
    ),
    "goods": (
        "Procurement",
        "Compare supplier quotes at the same order size and check defect rates.",
    ),
    "sales": (
        "Commercial",
        "Review order mix and test a follow-up call with a small customer group.",
    ),
}


def investigate(data, details, intent):
    old, new = data["old"], data["new"]
    groups = []
    for q, t in [(3, old), (4, new)]:
        if total([r for r in details if r["quarter"] == q]) != t:
            raise ValueError("Detail mismatch")
    rates = {
        k: pressure(old, new, k) for k in ["freight", "discounts", "returns", "goods"]
    }
    key = "sales" if intent == "sales" else max(rates, key=rates.get)
    for field, values in [("region", REGIONS), ("product", PRODUCTS)]:
        for name in values:
            subset = [r for r in details if r[field] == name]
            if not subset or len(subset) == len(details):
                continue
            a, b = [total([r for r in subset if r["quarter"] == q]) for q in (3, 4)]
            impact = (
                b["revenue"] - a["revenue"] if key == "sales" else pressure(a, b, key)
            )
            groups.append(
                dict(name=name, dimension=field, impact=impact, before=a, after=b)
            )
    focus = max(
        groups, key=lambda r: abs(r["impact"]) if key == "sales" else r["impact"]
    )
    owner, task = PLAYBOOK[key]
    return dict(
        rates=rates,
        driver=key,
        focus=focus,
        owner=owner,
        task=focus["name"] + " · " + task,
    )


def money(x):
    return f"₹{abs(x) / 100000:.2f} lakh" if abs(x) >= 100000 else f"₹{abs(x):,}"


def describe(x):
    return (
        "rose by "
        if x > 0
        else "fell by "
        if x < 0
        else "was unchanged at a difference of "
    ) + money(x)


def explain(d):
    o, n = d["old"], d["new"]
    if d["intent"] == "forecast":
        f = d["forecast"]
        return f"Q1 2026 profit is projected at {money(f['next'])}. The average absolute miss across four 2025 checks was {money(f['holdout_mae'])}."
    focus = d["focus"]
    if d["intent"] == "sales":
        return f"Net sales {describe(n['revenue'] - o['revenue'])}. The largest absolute segment change was in {focus['name']}, where sales {describe(focus['impact'])}."
    first = f"Profit {describe(n['profit'] - o['profit'])} as net sales {describe(n['revenue'] - o['revenue'])}."
    if d["intent"] == "costs":
        first = f"Operating costs including goods {describe(n['revenue'] - n['profit'] - o['revenue'] + o['profit'])}."
    k = d["driver"]
    unit = "units" if k == "freight" else "gross"

    def fmt(z):
        v = z[k] / z[unit]
        return f"₹{v:.1f} per unit" if k == "freight" else f"{v:.1%} of gross sales"

    label = {
        "freight": "shipping",
        "discounts": "discounts",
        "goods": "product costs",
        "returns": "returns",
    }[k]
    return f"{first} After adjusting for sales volume, {label} added the most cost. For {focus['name']}, {label} went from {fmt(focus['before'])} to {fmt(focus['after'])}."
