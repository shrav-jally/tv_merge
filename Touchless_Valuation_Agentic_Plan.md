# Touchless Valuation - Agentic AI Workflow and Implementation Plan

Prepared on: 2026-07-13  
Source workbook: TV_New verison.xlsx

## Deliverable 1 - Executive Single Slide (Content Blueprint)

Slide title: Touchless Valuation - Agentic AI End-to-End Workflow

```mermaid
flowchart LR
  U[User] --> IA[Interview Agent]
  IA --> AR{Annual Report Available?}
  AR -- Yes --> FE[Company Intelligence Extractor Agent]
  AR -- No --> API1[API Layer: D&B + Karza (Listed Only)]
  FE --> API1
  API1 --> RF[Reflection Agent]
  RF --> HV[User Validation / Corrections]
  HV -->|If missing params| IA
  HV --> PD[Peer Discovery Agent]
  PD --> L{Listed?}
  L -- Yes --> KPeers[Karza Peer Pull]
  L -- No --> RPDF[Mandatory Annual Report PDF]
  RPDF --> UEX[Unlisted Extractor Route]
  UEX --> KPeers
  KPeers --> PDE[Peer Data and Governance Extraction Agent]
  PDE -->|Primary| KData[Karza Financial Data]
  PDE -->|Fallback| FE2[Company Intelligence Extractor API]
  KData --> VE[Valuation Engine - Static Formulas]
  FE2 --> VE
  VE --> FR[Final Valuation Report + Confidence Score]
```

## Deliverable 2 - Implementation Planning Sheet

| Stage | Agent | Purpose | Inputs | Outputs | APIs Used | Decision Logic | Fallback Strategy | Human Intervention | Deliverables | Dependencies |
|---|---|---|---|---|---|---|---|---|---|---|
| Stage 1 - Interview Intake | Interview Agent | Capture company identity and begin valuation workflow | Company name, annual report availability | Intake context | None | Ask only required questions | API-only route only for listed firms; unlisted requires report PDF | User enters baseline details | Session context | Frontend + auth |
| Stage 1 - Report Extraction | Company Intelligence Extractor Agent | Extract financial, company profile, and governance details from annual report | Uploaded annual report | Structured extracted fields | In-house Financial Extractor API | Extract required valuation and comparability fields | Flag low-confidence fields for confirmation | Mandatory HITL: user confirms extracted data | Parsed profile JSON | Document parser + OCR |
| Stage 1 - API Enrichment | Interview Agent Orchestrator | Fetch third-party data and merge with extracted data | Company keys (name/CIN/PAN) | Merged company profile | D&B, Karza | Keep source priority and provenance | Use existing values when API gaps occur | User resolves conflicts | Enriched profile | API gateway |
| Stage 1 - Reflection | Reflection Agent | Reflect discovered data and close missing fields | Merged profile + required parameters | Final validated profile | None | If 18/20 found, ask only remaining 2 | Re-query user for unresolved Stage-1 fields | Mandatory user approval | Approved profile | Validation rules |
| Stage 2 - Peer Discovery | Peer Discovery Agent | Identify and rank peers | Validated target profile | Peer candidate list | Karza | Priority: Industry, Sector, Size/Scale, Geography | Route unlisted to mandatory report-driven extractor path | Unlisted route requires report confirmation | Ranked peers | Industry classifier |
| Stage 2 - Unlisted Routing | Extractor API Orchestrator | Handle unlisted target companies via mandatory report route | Unlisted status + uploaded annual report PDF | Proxy peers | In-house Financial Extractor API | Extractor derives comparables from uploaded report; API-only route disabled | If report missing, block and request upload | Mandatory HITL: confirm extracted unlisted data | Fallback peer set | Proxy matching |
| Stage 3 - Peer Data Primary | Peer Data Extraction Agent | Collect peer metrics | Peer list | Peer financial dataset | Karza | API-first for each peer | Call extractor only for missing data | No routine intervention | Peer dataset | Karza availability |
| Stage 3 - Peer Data Fallback | Company Intelligence Extractor Agent | Fill peer data gaps | Missing fields list | Gap-filled peer dataset | In-house Financial Extractor API | Invoke only when API completeness below threshold | Return partial with confidence penalty | No human-in-loop after Stage 1 | Gap-fill log | Document fetch service |
| Stage 4 - Valuation | Valuation Engine | Compute valuation output | Target profile + peer multiples | EV and Equity value | None | Primary EV/EBITDA, fallback EV/Revenue, net debt bridge | Fallback to EV/Revenue when needed | No human-in-loop after Stage 1 | Valuation result | Formula library |
| Stage 4 - Confidence | Confidence Scoring Service | Assess reliability | Peer quality, completeness, recency, convergence | Confidence level | None | 7-factor weighted model | Trigger automated caution annotation on low confidence | No human-in-loop after Stage 1 | Confidence memo | Scoring rules |
| Stage 4 - Reporting | Reporting Service | Create final consumable output | Valuation + confidence + provenance | Final report | None | Publish after integrity checks pass | Hold output only on integrity failures | No human-in-loop after Stage 1 | PDF/Excel report | Template engine |

## Data Required - What To Use vs Not Use (from workbook)

### Must use for core valuation
- Revenue (INR Crore): Source=D&B / Corpository / Karza | Use=EV/Revenue valuation; EBITDA margin; revenue growth; scale band
- Revenue - Prior Year (INR Crore): Source=User | Use=Revenue growth YoY calculation
- EBITDA (INR Crore): Source=D&B / Corpository / Karza | Use=EV/EBITDA valuation (primary); EBITDA margin
- Total Debt (INR Crore): Source=D&B / Corpository / Karza | Use=Net Debt; equity bridge
- Cash and Cash Equivalents (INR Crore): Source=D&B / User | Use=Net Debt; equity bridge
- EV / EBITDA (x (multiple)): Source=User | Use=Primary valuation multiple — median applied to target EBITDA
- EV / Revenue (x (multiple)): Source=User | Use=Fallback valuation multiple
- EBITDA Margin (decimal / %): Source=Karza | Use=Margin-similarity scoring in discovery
- Revenue Growth YoY (decimal / %): Source=User | Use=Growth-comparability scoring in discovery
- Enterprise Value (INR Crore): Source=User | Use=Numerator of EV/EBITDA and EV/Revenue
- Revenue (INR Crore): Source=Karza | Use=Denominator of EV/Revenue; peer scale reference
- Market Capitalisation (INR Crore): Source=User | Use=Peer scale / liquidity reference for peer reliability

### Must use for peer selection
- Industry / Sector Match: Exact match on GICS Sub-Industry code; if < 3 matches, expand to Industry level
- Geographic Similarity: Priority: Domestic → Emerging Markets → Global. Apply country risk premium adjustment if expanding
- Revenue Scale: Filter: Target Revenue × 0.5 ≤ Comp Revenue ≤ Target Revenue × 2
- EBITDA Margin Similarity: Filter: |Comp EBITDA Margin - Target EBITDA Margin| ≤ 10pp
- Growth Profile: Rank by growth rate proximity; exclude outliers with >3x growth differential

### Use as secondary / optional
- Governance and compliance metadata (director details, filing metadata, granular GST/EPF operational fields)
- Shareholding and associated-party details for context and diligence, not core multiple calculation
- Market microstructure fields (daily price highs/lows) unless used in volatility overlay

### Do not use in core valuation formula
- Litigation document path fields and raw sanction feed metadata
- Watchlist-only flags as direct valuation multipliers (keep as risk overlay in final memo)
- Unstructured text-only data points without standardized mapping

## Deliverable 3 - Required Inventory

### AI Agents required
- Interview Agent
- Company Intelligence Extractor Agent
- Reflection Agent
- Peer Discovery Agent
- Peer Data Extraction Agent

### APIs required
- Karza (primary peer and company data)
- D&B (company enrichment)
- Unlisted Annual Report PDF (mandatory input for unlisted route)
- In-house Financial Data Extractor API (target + peer fallback extraction)

### Internal services
- API orchestration and source-priority resolver
- Validation rules engine
- Valuation formula engine
- Confidence scoring service
- Report generation and audit trail service

### Data stores
- Target company profile store
- Peer company data store
- Valuation results store
- Session and approval log store

### Validation checkpoints
- Post-interview profile validation
- Post-peer-discovery peer quality review
- Pre-report confidence threshold check

### Reflection loops
- Interview Agent <-> Reflection Agent <-> User correction loop
- Unlisted fallback loop (mandatory report PDF -> extractor-derived comparables)

### Human approval points
- Target profile confirmation (Stage 1 only)
- Mandatory HITL confirmation for extracted report data before use
- Unlisted route requires report PDF input; API-only path is disabled

## Deliverable 4 - Architecture Diagram

```mermaid
flowchart TD
  U[User]
  IA[Interview Agent]
  APIL[API Layer]
  FDA[Company Intelligence Extractor Agent]
  RA[Reflection Agent]
  PDA[Peer Discovery Agent]
  PDEA[Peer Data Extraction Agent]
  VE[Valuation Engine]
  FR[Final Report]

  U --> IA
  IA --> APIL
  IA --> FDA
  APIL --> RA
  FDA --> RA
  RA --> PDA
  PDA --> PDEA
  PDEA --> VE
  VE --> FR

  K[Karza API] --> APIL
  D[D&B API] --> APIL
  R[Unlisted Report PDF] --> PDA
  F[Company Intelligence Extractor API] --> FDA
  F --> PDEA
```

## Deliverable 5 - Project Planning Table

| Module Name | Owner | Complexity (Low/Medium/High) | Development Priority | Dependencies | Estimated Sprint | Risks | Notes |
|---|---|---|---|---|---|---|---|
| Interview Agent UX and Dialogue | AI Lead + Product | High | P0 | Session store, prompt templates | Sprint 1-2 | Incomplete question coverage | Focus on minimal questions for missing fields |
| Annual Report Upload and Parsing | AI Lead | High | P0 | Document storage, extractor API | Sprint 1-3 | Extraction quality variance | Add confidence and citation per field |
| API Orchestration Layer | Integration Lead | High | P0 | Karza, D&B | Sprint 1-2 | Rate limit and service outage | Use retry, caching, and failover |
| Reflection and Validation Loop | AI Lead + BA | Medium | P0 | Profile schema | Sprint 2 | User fatigue | Only ask unresolved fields |
| Peer Discovery Engine | Data Science Lead | High | P0 | Complete profile | Sprint 2-3 | Weak comparables | Strict priority sequence from workbook |
| Unlisted Proxy Resolver | Data Science Lead | Medium | P1 | Unlisted report ingestion | Sprint 3 | Missing report | Mandatory report gate before proxy resolution |
| Peer Data API-First Extractor | Integration Lead | Medium | P0 | Karza | Sprint 3 | Missing peer metrics | Fallback extractor invoked only when required |
| Valuation Formula Engine | Quant Lead | Medium | P0 | Peer data + target data | Sprint 3-4 | Formula drift | Version-control formulas |
| Confidence Scoring Module | Risk Analytics Lead | Medium | P1 | Valuation outputs | Sprint 4 | Misleading confidence | Use workbook 7-factor logic |
| Reporting and Audit Trail | Backend Lead | Low | P1 | All stage outputs | Sprint 4 | Weak traceability | Persist source provenance |
| Automation Governance Rules | Platform Lead | Medium | P1 | Rule engine | Sprint 4-5 | Rule gaps | Enforce HITL confirmation for report-derived data |
| Production Monitoring | DevOps Lead | Medium | P1 | Observability stack | Sprint 5 | Silent failures | Alert on data completeness and confidence drops |