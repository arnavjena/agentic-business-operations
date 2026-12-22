"""Publish only the 20 reproducible demo responses. No credentials or live actions."""

from app.agent import investigate_question
from app.db import init, REGIONS
import asyncio, json
from pathlib import Path

QUESTIONS = [
    "Why did profit fall while sales grew?",
    "How did net sales change?",
    "Which costs need attention?",
    "Forecast next quarter’s profit",
]


async def main():
    init()
    data = {}
    for scope in ["All", *REGIONS]:
        data[scope] = []
        for q in QUESTIONS:
            result = await investigate_question(q, scope)
            result.pop("elapsed_ms")
            data[scope].append(result)
    page = Path("app/template.html").read_text(encoding="utf-8")
    Path("docs/index.html").write_text(
        page.replace("__CASES__", json.dumps(data, separators=(",", ":"))).replace(
            "__QUESTIONS__", json.dumps(QUESTIONS)
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    asyncio.run(main())
