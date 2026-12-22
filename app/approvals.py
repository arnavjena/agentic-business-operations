"""A one-way decision and the internal work order commit together."""

import json, uuid
from datetime import datetime, timezone
from sqlalchemy import select, update
from .db import engine, cases, tickets, events


def now():
    return datetime.now(timezone.utc).isoformat()


def propose(result):
    if "task" not in result:
        return None
    case = uuid.uuid4().hex
    with engine.begin() as c:
        c.execute(
            cases.insert().values(
                id=case, state="pending", payload=json.dumps(result), created=now()
            )
        )
        c.execute(
            events.insert().values(
                case_id=case, event="proposed", actor="agent", at=now()
            )
        )
    return case


def decide(case, decision):
    if decision not in ("approve", "reject"):
        raise ValueError("Unknown decision")
    state = "approved" if decision == "approve" else "rejected"
    with engine.begin() as c:
        changed = c.execute(
            update(cases)
            .where(cases.c.id == case, cases.c.state == "pending")
            .values(state=state)
        ).rowcount
        row = c.execute(select(cases).where(cases.c.id == case)).mappings().first()
        if not row:
            raise KeyError(case)
        if row["state"] != state:
            raise ValueError("Already decided")
        if changed:
            d = json.loads(row["payload"])
            if decision == "approve":
                c.execute(
                    tickets.insert().values(
                        case_id=case, owner=d["owner"], task=d["task"], created=now()
                    )
                )
            c.execute(
                events.insert().values(
                    case_id=case, event=state, actor="reviewer", at=now()
                )
            )
        return dict(
            id=case,
            state=state,
            ticket=case if state == "approved" else None,
            changed=bool(changed),
        )


def history():
    with engine.connect() as c:
        return {
            t.name: [
                dict(r)
                for r in c.execute(select(t).order_by(key.desc()).limit(50)).mappings()
            ]
            for t, key in [(tickets, tickets.c.created), (events, events.c.id)]
        }
