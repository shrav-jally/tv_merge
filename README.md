# Touchless Valuation — Agentic MSME Comparable-Company Engine

An end-to-end pipeline that produces ranged, confidence-scored equity valuations for Indian MSMEs using comparable-company analysis. The system is designed as a 4-stage agentic workflow with deterministic valuation at its core.

## Architecture

```
Stage 1: Interview & Enrichment        Stage 2: Peer Discovery
┌─────────────────────┐               ┌──────────────────────┐
│ Interview Agent     │               │ Peer Discovery       │
│ Company Intelligence│───┐     ┌────▶│ (5-dimension scoring)│
│ Reflection Agent    │   │     │     │ Listed/Unlisted Route│
│ API Enrichment      │   │     │     └──────────┬───────────┘
└─────────────────────┘   │     │                │
                          ▼     │                ▼
                   Stage 3: Peer Data     Stage 4: Valuation & Output
                   ┌──────────────────┐   ┌──────────────────────────┐
                   │ Peer Financial   │   │ Valuation Engine         │
                   │ & Governance     │──▶│ (EV/EBITDA, EV/Revenue)  │
                   │ Extraction       │   │ Confidence Scoring       │
                   └──────────────────┘   │ Report + Audit Trail     │
                                          └──────────────────────────┘
```

## Tech Stack

- **Backend:** FastAPI (Python 3.10+), Uvicorn
- **Agent Framework:** LangGraph (StateGraph)
- **PDF Extraction:** 9-layer pipeline (pdfplumber, PyMuPDF, Qwen3-VL-8B VLM)
- **Data:** SQLite (`realdata.db`) with 42,951 real Indian companies from D&B-sourced Excel workbooks
- **Frontend:** Self-contained HTML/JS SPA + interactive workflow visualizer

## Quick Start

```bash
# 1. Navigate to the application directory
cd tv_merge

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
.\venv\Scripts\Activate.ps1

# Linux/macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Build the database from Excel workbooks (first time only)
python etl.py

# 5. Configure environment
copy .env.example .env
# Edit .env and fill in API keys (GROQ_API_KEY, KARZA_API_KEY, QWEN_API_BASE, etc.)

# 6. Start the server
uvicorn app:app --port 8733 --reload
```

### Access Points

| URL | Description |
|-----|-------------|
| `http://localhost:8733/docs` | Swagger API documentation |
| `http://localhost:8733/health` | Health check |
| `http://localhost:8733/` | Upload UI (extraction) |
| `http://localhost:8733/api/v1/valuations?name=<company>` | Valuation JSON |
| `http://localhost:8733/api/v1/valuations/report?name=<company>` | HTML valuation report |
| `http://localhost:8733/api/v1/companies/suggest?q=<query>` | Company name autocomplete |
| `ui/index.html` | Main SPA (open directly in browser) |
| `ui/workflow.html` | Interactive agentic flow visualizer |

## API Endpoints

### Valuation (`/api/v1/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Liveness + readiness check |
| GET | `/api/v1/status` | Data source info, universe size |
| GET | `/api/v1/companies/suggest?q=&limit=` | Company name autocomplete |
| GET | `/api/v1/valuations?name=` | Full valuation JSON |
| GET | `/api/v1/valuations/report?name=` | Self-contained HTML report |
| GET | `/api/v1/validation` | Observed-market validation |
| GET | `/api/v1/database/status` | ETL report of realdata.db |

### Extraction (`/extract/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/extract/full` | Full 9-layer extraction pipeline |
| POST | `/extract` | Legacy VLM-only extraction (JSON) |
| POST | `/extract/excel` | Legacy VLM-only extraction (Excel) |
| POST | `/extract/zip` | Legacy VLM-only extraction (ZIP) |

## Project Structure

```
tv_merge/
├── app.py                    # Unified FastAPI entry point (port 8733)
├── valuation_run.py          # Orchestrator: DUNS → peer discovery → valuation → confidence → dashboard
├── etl.py                    # One-time ETL: 9 Excel workbooks → realdata.db (SQLite)
├── validate.py               # Observed-market validation: engine EV vs NSE market caps
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
│
├── agents/                   # LangGraph-based conversational agents
│   ├── intake.py             # Interview Agent: 12-node LangGraph StateGraph
│   └── extraction_agent.py   # Company Intelligence Extractor (partial bridge)
│
├── api/routers/              # API route handlers
│   ├── valuation.py          # Valuation endpoints
│   └── extraction.py         # Extraction endpoints
│
├── core/                     # Deterministic valuation engine (no AI/LLM)
│   ├── pipeline.py           # Peer discovery, multi-method valuation, confidence scoring
│   ├── calibration.py        # Damodaran NYU sector anchors
│   ├── audit.py              # Structured tamper-evident audit trail
│   └── chat_agent.py         # Groq LLM chatbot for parameter extraction
│
├── extraction/               # 9-layer PDF extraction pipeline
│   ├── extraction_pipeline.py  # Full 9-layer orchestrator
│   ├── pdf_ingestion.py        # pdfplumber + PyMuPDF page extraction
│   ├── vlm_extractor.py        # Qwen3-VL-8B VLM extraction
│   ├── taxonomy.py             # 17-category hybrid LLM + keyword classification
│   ├── table_detector.py       # Heuristic table detection
│   ├── section_consolidator.py # 3-pass section registry from TOC + headings
│   ├── source_routing.py       # Field → source priority mapping
│   ├── validation_engine.py    # Completeness/quality scoring (0–10)
│   ├── excel_builder.py        # Multi-sheet Excel workbook generation
│   ├── workbook_population.py  # 47-parameter valuation counterpart matrix
│   └── schemas.py              # Pydantic models for extraction layers
│
├── dashboard/
│   └── build_dashboard.py    # result.json → self-contained dashboard.html
│
├── data/realdata/
│   ├── client.py             # RealDnBClient: SQLite → D&B-schema interface
│   └── __init__.py
│
├── ui/
│   ├── index.html            # Main SPA: search, intake, 7-tab report, charts
│   └── workflow.html         # Interactive agentic flow visualizer
│
├── *.xlsx                    # Source Excel workbooks for ETL
└── Touchless_Valuation_Agentic_Plan.md  # Canonical implementation plan
```

## Implementation Status vs. Plan

The canonical plan (`Touchless_Valuation_Agentic_Plan.md`) defines a 4-stage, 5-agent pipeline. Below is the honest assessment of what is built versus what is planned.

### Stage Implementation

| Stage | Description | Status | Notes |
|-------|-------------|--------|-------|
| **Stage 1** — Interview, Extraction, Enrichment, Reflection | Interview Agent → Intelligence Extractor → API Enrichment → Reflection Agent | **~60%** | Interview Agent works. Extraction pipeline works independently. Reflection Agent is **not implemented**. API enrichment is simulated via local SQLite, not live D&B/Karza. |
| **Stage 2** — Peer Discovery | Peer Discovery Agent with priority ordering, listed/unlisted routing | **~70%** | Peer discovery works deterministically with 5-dimension scoring but is **not an agent**. No live Karza peer-pull. Unlisted routing is partially stubbed. |
| **Stage 3** — Peer Data Extraction | Peer financial, company, governance data collection | **~40%** | Peer data comes from `realdata.db` only. No API-first policy with extractor fallback. No separate agent. |
| **Stage 4** — Valuation, Confidence, Report | Deterministic valuation → confidence scoring → report | **~95%** | Multi-method valuation, 6-factor confidence, audit trail, and dashboard are production-quality. |

### Agent Implementation

| Plan Agent | Stage | Status |
|------------|-------|--------|
| Interview Agent | Stage 1 | **Implemented** — LangGraph StateGraph with 12 question nodes, deterministic validation |
| Company Intelligence Extractor Agent | Stage 1 | **Partially implemented** — extraction pipeline is functional, but bridge to valuation profile uses hardcoded mock values |
| Reflection Agent | Stage 1 | **Not implemented** — no agent reflects extracted data back for user confirmation |
| Peer Discovery Agent | Stage 2 | **Implemented as deterministic function** — not a LangGraph agent as planned |
| Peer Data Extraction Agent | Stage 3 | **Not implemented as agent** — peer data comes from same DB lookup |

### Known Gaps

1. **Reflection Agent (Stage 1)** — completely missing. The plan requires a mandatory approval checkpoint where the agent reflects the extracted profile, flags uncertain fields, and captures user corrections.
2. **Extraction → Valuation bridge** — `agents/extraction_agent.py` hardcodes mock values. The 9-layer extraction pipeline produces rich output but is not wired into the `Company` dataclass consumed by the valuation engine.
3. **No live API integration** — D&B and Karza calls are simulated via `realdata.db`. No real external API calls are made.
4. **Peer Discovery is deterministic, not agentic** — the plan envisions a LangGraph agent with adaptive filter relaxation; current implementation is a pure function.
5. **Peer Data Extraction Agent** — not implemented. Peers are looked up from the same database; no API-first policy with extractor fallback.
6. **Two subsystems operate independently** — the extraction pipeline and valuation engine do not communicate through an agent bridge.

### What Works End-to-End

- **Company search → valuation → scored report** with audit trail, SVG charts, and data lineage
- **PDF upload → 9-layer extraction → structured Excel** with 47-parameter valuation counterpart matrix
- **Guided intake** (12-question LangGraph agent) → custom company profile → valued against DB peers
- **Enrichment** — UI detects missing fields (debt, cash, depreciation) → user fills → re-valuation
- **Observed-market validation** — engine EV mid vs NSE market caps for listed companies
- **Interactive workflow visualizer** — 12-step timeline + SVG flowchart simulation

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8733` | Server port |
| `DATA_SOURCE` | `real` | Data source mode |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |
| `GROQ_API_KEY` | — | Groq API key (optional, for LLM chat + taxonomy) |
| `KARZA_API_KEY` | — | Karza API key (optional, not yet wired) |
| `QWEN_API_BASE` | — | On-prem Qwen server URL (for VLM extraction) |
| `QWEN_API_KEY` | — | Qwen API key |
| `QWEN_MODEL_NAME` | `qwen-vl-max` | Qwen VLM model name |

## Data Sources

The ETL (`etl.py`) ingests 9 Excel workbooks into `realdata.db`:

| File | Content |
|------|---------|
| `Basic Data.xlsx` | Company demographics, industry codes, listing status |
| `PL data.xlsx` | Profit & loss: revenue, EBITDA, depreciation, net profit |
| `BS data.xlsx` | Balance sheet: total debt, net worth, borrowings |
| `Product.xlsx` | Segment/product revenue breakdown |
| `Segment.xlsx` | Geographic and business segment data |
| `Forex.xlsx` | Foreign exchange earnings (export indicator) |
| `R&D.xlsx` | R&D expenditure |
| `Net worth.xlsx` | Net worth detail |
| `Shareholding.xlsx` | Shareholding and promoter details |

## Valuation Methodology

The engine implements multiple methods with triangulation:

| Method | Priority | Use Case |
|--------|----------|----------|
| EV/EBITDA | Primary | Standard operating valuation |
| EV/Revenue | Fallback | When EBITDA is unreliable or negative |
| EV/EBIT | Supplementary | Operating profit basis |
| P/BK | Defined | Book-value cross-check |
| RIV | Defined | Residual income valuation |

**Confidence scoring** uses 6 weighted components: profile completeness (0.20), peer coverage (0.20), EBITDA positivity (0.10), method count (0.10), triangulation (0.25), and comparability tightness (0.15).

## License

Internal use only.
