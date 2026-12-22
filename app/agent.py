"""Bounded planning with separate tool, verification and recommendation stages."""

from typing import TypedDict
from time import perf_counter
import json
from langgraph.graph import StateGraph, START, END
from .planner import route
from .tools import mcp, Scope
from .analysis import bridge, forecast, investigate, explain


class State(TypedDict, total=False):
    question: str
    scope: Scope
    intent: str
    rows: list
    result: dict
    trace: list
    usage: dict


async def read(name, scope):
    content = await mcp.call_tool(name, {"scope": scope})
    if isinstance(content, tuple):
        content = content[0]
    return json.loads(content[0].text)["rows"]


def classify(s):
    intent, mode, p, c = route(s["question"])
    return dict(
        intent=intent,
        trace=["plan"],
        usage=dict(mode=mode, input_tokens=p, output_tokens=c),
    )


async def ledger(s):
    rows = await read("monthly", s["scope"])
    return dict(
        rows=rows,
        trace=s["trace"] + ["monthly", "reconcile"],
        result=dict(scope=s["scope"], intent=s["intent"], **bridge(rows)),
    )


async def diagnose(s):
    detail = await read("breakdown", s["scope"])
    return dict(
        trace=s["trace"] + ["breakdown", "check rates"],
        result={**s["result"], **investigate(s["result"], detail, s["intent"])},
    )


def project(s):
    return dict(
        trace=s["trace"] + ["backtest"],
        result={**s["result"], "forecast": forecast(s["rows"])},
    )


def finish(s):
    d = s["result"]
    return dict(
        result={**d, "answer": explain(d)},
        trace=s["trace"] + ["review" if "task" in d else "report"],
    )


def refuse(s):
    return dict(
        result=dict(
            intent="unsupported",
            answer="Ask about profit, sales, expenses or the next quarter. Actions require a separate review.",
        ),
        trace=s["trace"] + ["stop"],
    )


def build():
    g = StateGraph(State)
    for f in (classify, ledger, diagnose, project, finish, refuse):
        g.add_node(f.__name__, f)
    g.add_edge(START, "classify")
    g.add_conditional_edges(
        "classify", lambda s: "refuse" if s["intent"] == "unsupported" else "ledger"
    )
    g.add_conditional_edges(
        "ledger", lambda s: "project" if s["intent"] == "forecast" else "diagnose"
    )
    g.add_conditional_edges(
        "diagnose", lambda s: "project" if s["intent"] == "profit" else "finish"
    )
    g.add_edge("project", "finish")
    for f in ["finish", "refuse"]:
        g.add_edge(f, END)
    return g.compile()


graph = build()


async def investigate_question(question, scope="All"):
    start = perf_counter()
    s = await graph.ainvoke(dict(question=question, scope=scope))
    return dict(
        **s["result"],
        trace=s["trace"],
        usage=s["usage"],
        elapsed_ms=round((perf_counter() - start) * 1000, 2),
    )
