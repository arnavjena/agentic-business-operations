# How the operations desk works

## Data and calculations

[The generator](app/db.py) uses a fixed random seed. Each of 48 months has four regions, three products and 30 orders per region-product pair. Prices, purchase costs and overhead are assumptions. Q4 includes extra express deliveries in the West, deeper kettle discounts and increased returns in the South. These interventions are known because we designed the simulation. The analysis code does not read the shock flags.

All database amounts use whole rupees. Gross sales minus discounts and returns gives net sales. Subtract goods, freight and allocated overhead for operating profit. The Q4 bridge is exact.

| Change | Effect on profit |
|---|---:|
| Gross sales | +₹24,82,550 |
| Goods | −₹14,39,879 |
| Discounts | −₹7,59,931 |
| Freight | −₹12,22,454 |
| Returns | −₹2,02,500 |
| Overhead | −₹25,920 |
| Total | −₹11,68,134 |

The diagnosis compares actual Q4 spend with the Q3 rate applied to Q4 activity. Freight uses units. Goods, discounts and returns use gross sales. Fixed overhead appears in the bridge but is excluded from the variable-rate comparison. The agent ranks these gaps, then looks at regions and products separately. Groupings overlap and must never be added together. Sales questions instead rank the absolute change in net sales. A large gap is an investigation lead. Changes to product mix, destination and service promises can all affect rates.

## Decision path

```mermaid
flowchart TD
    A[Question and region] --> B[Choose an investigation]
    B -->|Unsupported| C[Stop]
    B -->|Supported| D[Read monthly totals and verify profit]
    D -->|Forecast| E[Check historical forecasts]
    D -->|Sales, costs or profit| F[Check product and region details]
    F -->|Profit| E
    F -->|Sales or costs| G[Propose a task]
    E -->|Profit| G
    E -->|Forecast only| H[Report estimate]
    G --> I{Reviewer decision}
    I -->|Approve| J[Create internal ticket]
    I -->|Reject| K[Record rejection]
```

- [LangGraph](app/agent.py) coordinates the investigation. The model only chooses an intent. Python selects tools, validates the accounting identity and writes the explanation from calculated values.
- The graph calls the in-process [FastMCP registry](app/tools.py). External MCP clients can use the same two read tools over standard input and output. Scope is validated and bound as a SQL value. There is no arbitrary SQL or approval tool.
- [FastAPI](app/api.py) saves proposals outside the graph. The [decision handler](app/approvals.py) accepts only approve or reject. A conditional update, unique case ID, ticket and audit event share one transaction. Retries on the same case are safe. A new investigation creates a separate case.
- A shared reviewer key is a demo boundary. Before company use, add individual logins, per-region access, rate limits, read-only database credentials for tools, metrics, expiring proposals, and a reviewer inbox. The current activity endpoint is local and lists the latest 50 events and tickets. The key identifies a role, not an individual. A user may still ask an out-of-scope question that the classifier misreads.

## Run on macOS or Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export REVIEWER_KEY="$(python -c 'import secrets; print(secrets.token_hex(24))')"
echo "$REVIEWER_KEY"
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

### PostgreSQL and Docker

In PowerShell with Docker Desktop running, set two fresh local values. The database volume persists between restarts. Reuse the same database password when restarting an existing volume.

```powershell
$env:POSTGRES_PASSWORD = [guid]::NewGuid().ToString("N")
$env:REVIEWER_KEY = [guid]::NewGuid().ToString("N")
Write-Output $env:REVIEWER_KEY
docker compose up --build
```

The API listens on localhost port 8000. Stop with `docker compose down`. To use an existing isolated database set DATABASE_URL to a SQLAlchemy URL of the form `postgresql+psycopg://user:password@host/dbname`. Use a fresh empty database. Startup creates tables and generates the demonstration orders. Never point this at a live company database.

### Optional local language model

The [Qwen weights](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) are separate from this repository. The example uses a 491 MB quantized file and llama-cpp-python 0.3.38 on CPU. These PowerShell commands assume the Python environment is activated. On some systems the package may require a C++ toolchain.

```powershell
python -m pip install llama-cpp-python==0.3.38 --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
python -m scripts.get_model
$env:GGUF_PATH = "qwen.gguf"
$env:PLANNER = "gguf"
python -m scripts.evaluate
python -m uvicorn app.api:app
```

The grammar limits the local model to five possible labels. It can still choose the wrong one. Remove PLANNER to restore the default router.

### Optional model API

Set PLANNER to `api`, CHAT_URL to a trusted chat completions endpoint, MODEL_NAME to its model ID, and MODEL_KEY only if required. The endpoint receives the routing instructions and user question. It receives no order rows or reviewer key. Use synthetic questions only. Unknown response labels stop the investigation. This adapter was tested with a simulated response. No paid provider was used.

### Verify the tools

```bash
python -m pytest -q
python -m scripts.check_mcp
python -m scripts.evaluate
python -m scripts.demo
```

The last command regenerates docs/index.html. Use the default PLANNER for the published sample. To connect an MCP client, run `python -m app.tools` from the repository root with the same environment as the API. Tool names are monthly and breakdown. Valid scopes are All, West, East, North and South.

## Evaluation

The 30 prompts are hand-written in [the evaluation script](scripts/evaluate.py). There are six per intent including six unsupported requests. This is a regression suite, not an independent sample of real users. A pass requires the expected intent and, for supported questions, a reconciled profit change and the expected forecast and task fields. The rules missed “What is eating our budget?” Review the individual [rule](reports/rules.csv) and [model](reports/gguf.csv) results. Policy-blocked requests bypass both planners.

The SQL check groups a second copy of the seeded orders in Python and compares eight numeric fields in 288 groups across five scopes. A match checks the two fixed query templates. It does not measure free-form SQL generation. Test cases cover reviewer authentication, simultaneous approvals, rejection, unsupported questions, SQL parameter validation, invalid model output and incomplete history.

Timing covers one shuffled pass through the graph on CPU with SQLite, including model loading on first use. It excludes network delivery to a browser and the approval delay. Execution errors count raised exceptions separately from wrong answers. The API fee for a remote run is unknown unless token counts and both per-million prices INPUT_USD_M and OUTPUT_USD_M are supplied. Local runs incur no external inference charges.

For the forecast, the first four quarters supply history. Quarters 5–12 choose between repeating the last quarter and repeating the same quarter last year by mean absolute error. Quarters 13–16 test the selected rule using only information available at each forecast date. Company-wide, the seasonal rule won with ₹3,39,578 average error against ₹7,11,197, then missed by ₹6,95,224 on the four final checks. There are too few quarters to establish long-term reliability.
