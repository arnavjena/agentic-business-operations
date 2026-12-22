"""FastAPI serves the analyst and a separate reviewer-only operation."""

from contextlib import asynccontextmanager
import os, secrets
from typing import Literal
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from .db import init
from .agent import investigate_question
from .tools import Scope
from .approvals import propose, decide, history


@asynccontextmanager
async def lifespan(app):
    init()
    yield


app = FastAPI(title="Operations desk", lifespan=lifespan)


class Ask(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=240)
    scope: Scope = "All"


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve", "reject"]


@app.get("/")
def page():
    return HTMLResponse(
        Path("docs/index.html")
        .read_text(encoding="utf-8")
        .replace("live=false;", "live=true;")
    )


@app.post("/api/investigate")
async def ask(body: Ask):
    result = await investigate_question(body.question, body.scope)
    result["case"] = propose(result)
    return result


@app.post("/api/review/{case}")
def review(case: str, body: Review, x_reviewer_key: str = Header(default="")):
    key = os.getenv("REVIEWER_KEY")
    if not key or not secrets.compare_digest(x_reviewer_key.encode(), key.encode()):
        raise HTTPException(403, "Reviewer key required. See local setup.")
    try:
        return decide(case, body.decision)
    except KeyError:
        raise HTTPException(404, "Unknown case")
    except ValueError:
        raise HTTPException(409, "Decision already recorded")


@app.get("/api/activity")
def activity():
    return history()
