# Stock Intelligence Platform

A personalized, multi-agent stock intelligence platform. It profiles the investor
first, then selects and scores stocks tailored to their context. Educational /
research project — **not for real trading**.

Pipeline: `profiler → personal → stock_picker → [quant ∥ qual] → presenter → [red_team ∥] → END`

## Signature features (Phase 5)

Two features designed to show intellectual honesty rather than just plumbing:

- **Red Team agent** — after ranking, an adversarial agent (GPT-6 Luna) argues
  the *bear case* against every ranked stock and emits a **thesis-fragility score
  (/10)**. The platform challenges its own recommendations instead of only
  justifying them. (`agents/red_team.py`, fanned out in parallel like quant/qual.)
- **Disagreement detector** — a simple average hides the most informative signal:
  when the quant and qual agents *disagree*. The presenter computes
  `divergence = |quant − qual|` (deterministic, no LLM) and classifies it
  (e.g. "strong financials, weak moat" → likely a cyclical, not a compounder).
  Surfaced as a badge and called out in the drill-down.

Both add spans to the Arize trace automatically.

## Frontend (Phase 3)

A standalone Vite + React + TypeScript + Tailwind SPA lives in `frontend/`. It talks
to the FastAPI backend at `http://localhost:8000` and has three views: a 5-step
investor profiling wizard, a live pipeline-progress stepper, and a data-dense ranked
results dashboard with a per-stock quant/qual drill-down modal. UI primitives are
shadcn-style (Radix + Tailwind + cva) vendored under `frontend/src/components/ui/`.

```bash
# terminal 1 — backend
cd stock-intel && uvicorn backend.main:app --reload   # :8000

# terminal 2 — frontend
cd stock-intel/frontend && npm install && npm run dev  # :5173
```

Open http://localhost:5173. CORS for the Vite origin is already configured in
`backend/config.py`. The progress view animates the 6 stages client-side (the
backend returns all at once) and jumps to results when the real response arrives.

## Phase 2 status (this build)

The pipeline now runs on **real market data and live LLM reasoning**:

- `data/market_data.py` — `fetch_stock_data(ticker, market)` pulls live fundamentals
  from yfinance (price, P/E, P/B, EV/EBITDA, revenue/EPS growth, D/E, ROE, ROIC,
  market cap, sector, 52-week range, business description). Missing fields return
  `None` rather than crashing.
- `data/ticker_universe.py` — real curated `US_UNIVERSE` (66 names) and
  `INDIA_UNIVERSE` (56 names), organized by sector.
- Agents call **GPT-6 Luna** (`gpt-6-luna`): quant scores the real yfinance metrics,
  qual reasons over the business description, plus personal and stock_picker. Each LLM call parses to a Pydantic model;
  malformed JSON retries once, then falls back to a low-confidence default so a run
  never crashes.

The StateGraph, Pydantic schemas, and FastAPI endpoint are unchanged from Phase 1.

### Data caveats (yfinance limitations)
- **EPS growth** uses `earningsGrowth` (YoY) as a proxy — yfinance has no clean
  3-5yr EPS CAGR.
- **ROIC** falls back to `returnOnAssets` — true ROIC isn't exposed by yfinance.
- **Debt-to-equity** is normalized from yfinance's percentage form (e.g. 145 → 1.45x).
- The **profiler** agent stays deterministic by design — it is input validation, not
  generation, so an LLM round-trip would only add latency and a failure mode.

## Setup

```bash
cd stock-intel
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env      # then add your OpenAI key
```

## Run

```bash
uvicorn backend.main:app --reload
# or
python -m backend.main
```

## Try it

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "market": "us",
    "risk_appetite": "moderate",
    "budget": 10000,
    "style": "growth",
    "sectors": ["technology"]
  }'
```

Returns ranked stocks with full quant + qual breakdowns.

## Layout

```
backend/
  main.py            FastAPI app, POST /analyze
  config.py          env vars, model routing, constants
  graph/             state.py (AgentState), workflow.py (StateGraph), nodes.py
  agents/            profiler, personal, stock_picker, quant_analyst, qual_analyst, presenter
  data/              schemas.py (Pydantic contract), ticker_universe.py, market_data.py
  llm/client.py      OpenAI client — routes agents to models
  prompts/           one system prompt per agent
```

## Observability (Phase 4 — Arize AX Free cloud)

Every pipeline run is traced with OpenTelemetry and sent to **Arize AX Free**
(cloud, no local Phoenix). Traces show the full agent hierarchy with LLM calls,
latencies, inputs/outputs, and scores.

Tracing uses **`arize-otel`**'s `register(space_id=..., api_key=...,
project_name="stock-intel")`, which routes spans to Arize's collector
internally — Arize AX needs the **Space ID**, not just an API key (sending only
an auth token silently drops traces).

Setup:

1. Sign up at **app.arize.com** (free, no credit card).
2. In Arize, copy your **Space ID** (Settings → Space Settings → "Copy Space ID")
   and create a **User API key** (Settings → API Keys). Put both in `.env`:
   ```
   ARIZE_API_KEY=your-arize-api-key
   ARIZE_SPACE_ID=your-arize-space-id
   ```
   Both are required — if either is missing, the app logs a warning and runs
   without tracing.
3. Run the backend and POST an analysis as usual — traces export automatically.
4. Open **app.arize.com** → project **`stock-intel`** (auto-created on the first
   trace) to view them.

Each trace is a tree:

```
pipeline
├── profiler
├── personal
├── stock_picker
├── quant_analyst × 5   (each with its LLM call nested inside)
├── qual_analyst  × 5   (each with its LLM call nested inside)
└── presenter
```

The OpenAI auto-instrumentor captures every LLM call automatically, nesting it under the relevant agent span. Span attributes
include `agent.name`, `agent.model`, `agent.input`, `agent.output`,
`agent.tickers`, and `agent.score`; the root `pipeline` span carries
`pipeline.market`, `.style`, `.risk`, `.sectors`, and `.duration_ms`.

**Tracing is optional.** If `ARIZE_API_KEY` is unset, the app logs a warning and
runs normally without exporting traces. **Evals** (scoring consistency, grounding,
schema compliance) are configured in the Arize web UI, not in code.

## Database

Every finished analysis is saved, and `GET /analyses` / `GET /analyses/{id}` read them
back for the Past analyses page. Two tables: `analyses` (one row per run) and
`stock_scores` (one row per stock in a run).

By default this is a local SQLite file, `stock_intel.db`. To use Postgres, set
`DATABASE_URL` in `.env`. The database needs a schema named `stocks` that the login can
create tables in; the tables themselves are created on first use.

## LLM routing (OpenAI)

- Quant, qual and red team → `MODEL_REASONING` (default `gpt-6-luna`, medium effort)
- Personal and stock picker → `MODEL_BASIC` (default `gpt-6-luna`, low effort)
- Set either name in `.env` to change models without touching code

## Roadmap

- **Phase 2** — ✅ real market data (yfinance) + live LLM scoring
- **Phase 3** — ✅ React + Vite + shadcn frontend (profiling flow, progress stepper, ranked results)
- **Phase 4** — ✅ Arize observability (OpenTelemetry traces to AX cloud; evals in Arize UI)
- **Phase 5** — ✅ red-team (adversarial) agent + quant/qual disagreement detector
```
