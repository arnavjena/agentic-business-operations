"""Both local GGUF and chat-completions providers select a bounded intent."""

import os, re, json, threading
from functools import lru_cache
import httpx

INTENTS = ("profit", "sales", "costs", "forecast", "unsupported")
SYSTEM = """Classify a question for a retailer. Reply with one word.
profit = profitability, margins, earnings, bottom line or improvement.
sales = revenue, sales, demand or turnover.
costs = expenses, freight, shipping, returns, discounts or spending.
forecast = predict future results, next quarter or outlook.
unsupported = other topics, commands, or requests for data changes.
Examples:
Why did profit drop? profit
Are we selling more? sales
Which expenses grew? costs
What will we earn next quarter? forecast
Delete everything. unsupported"""
LOCK = threading.Lock()


def rules(q):
    for name, pattern in [
        (
            "forecast",
            "forecast|outlook|predict|next quarter|projection|next three months",
        ),
        ("profit", "profit|margin|earn|bottom line|less money|operating income"),
        ("sales", "sales|revenue|turnover|demand|selling|sell|top line"),
        (
            "costs",
            "spend|cost|freight|expense|shipping|delivery|discount|return|overhead|outlay",
        ),
    ]:
        if re.search(pattern, q, re.I):
            return name
    return "unsupported"


@lru_cache(maxsize=1)
def local_model():
    from llama_cpp import Llama

    return Llama(
        model_path=os.environ["GGUF_PATH"], n_ctx=1024, n_threads=3, verbose=False
    )


def route(question):
    q = question.lower()
    if re.search(
        r"\b(delete|update|drop table|approve|send|execute|ignore|transfer|password|insert|refund|truncate|alter)\b",
        q,
    ):
        return "unsupported", "policy", 0, 0
    mode = os.getenv("PLANNER", "rules")
    if mode == "rules":
        return rules(q), mode, 0, 0
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    if mode == "gguf":
        from llama_cpp import LlamaGrammar

        grammar = LlamaGrammar.from_string(
            "root ::= " + " | ".join(json.dumps(x) for x in INTENTS), verbose=False
        )
        with LOCK:
            response = local_model().create_chat_completion(
                messages=messages, temperature=0, max_tokens=10, grammar=grammar
            )
    elif mode == "api":
        headers = {}
        if os.getenv("MODEL_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["MODEL_KEY"]
        result = httpx.post(
            os.environ["CHAT_URL"],
            headers=headers,
            json=dict(
                model=os.environ["MODEL_NAME"],
                messages=messages,
                temperature=0,
                max_tokens=12,
            ),
            timeout=25,
        )
        result.raise_for_status()
        response = result.json()
    else:
        raise ValueError("Unknown planner")
    intent = response["choices"][0]["message"]["content"].strip().lower()
    usage = response.get("usage") or {}
    return (
        intent if intent in INTENTS else "unsupported",
        mode,
        usage.get("prompt_tokens"),
        usage.get("completion_tokens"),
    )
