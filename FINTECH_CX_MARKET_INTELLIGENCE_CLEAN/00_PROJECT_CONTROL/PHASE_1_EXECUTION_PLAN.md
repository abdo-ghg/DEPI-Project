# Phase 1 Execution Plan — FinTech CX & Market Intelligence SaaS

> **Phase 0.6:** `APPROVED / CLOSED`  
> **Phase 0.7:** `REVIEW COMPLETED – MINOR CORRECTIONS MAY CONTINUE IN PARALLEL`  
> **Phase 1:** `AUTHORIZED / IN PROGRESS` (Effective: 2026-11-29)  
> **Committee Submission & Defense Deadline:** **December 6, 2026** (Rehearsal: December 5, 2026)

---

## 1. Objective
Deliver a **working, demonstrable end-to-end MVP** by December 5 for full rehearsal and December 6 for committee evaluation, preserving all mandatory security, tenant isolation, provenance, and human-in-the-loop (Copilot) requirements.

## 2. Technology Choices (Categorized Honestly)
| Category | Choice | Status | Rationale |
|---|---|---|---|
| **Confirmed** | Python 3.10, FastAPI, Pydantic, Uvicorn, `pytest`, `decimal.Decimal` | **Confirmed** | Installed, verified, zero external blockers. |
| **Provisional (MVP)** | SQLAlchemy + SQLite (`DATABASE_URL` PostgreSQL-ready) | **Provisional** | Runs locally with strict `tenant_id` scoping without Postgres container setup. |
| **Provisional (MVP)** | Provider-abstracted `LLMProvider` (`OfflineDeterministicProvider` + `Gemini`/`OpenAI` adapters) | **Provisional** | No API keys in env; ensures 100% reproducible offline demo + easy key drop-in. |
| **Provisional (RAG)** | Section-aware Hybrid Retriever (`sklearn` char-ngram sparse + optional dense adapter) | **Provisional** | Works offline; dense embeddings plug in when API key / local model is available. |
| **Provisional (UI)** | Streamlit (consuming FastAPI REST APIs) | **Provisional** | Fastest reliable path to functional Copilot Review + Dashboard before Dec 5 rehearsal. |
| **Deferred (Post-MVP)** | Self-service API key UI, external JS chat widget, live scraper→VectorDB sync, reducing-balance/penalty math | **Deferred** | Per approved Phase 0.6 (`ODP-001`, `ODP-002`, `ODP-006`). |

## 3. Seven-Day Execution Schedule (Nov 29 – Dec 6, 2026)
- **Nov 29 (Day 1):** Scope & stack lock, project scaffold (`src/`, `tests/`), DB schema (`tenant_id`), deterministic Calculator (`CALC-01..03`), RAG indexer/retriever, Transaction Lookup & Market Data read layer.
- **Nov 30 – Dec 1 (Days 2–3):** FastAPI endpoints (Contracts 1–5), trusted auth/`tenant_id` middleware, Hybrid Orchestrator + `Response Handler` typed provenance gate, `Audit_Logs`.
- **Dec 2 – Dec 3 (Days 4–5):** Provider-abstracted Router/Synthesis, full `TCK-1001..1012` & `EVAL-01..08` & cross-tenant negative test suite, Member 4 market analytics feed.
- **Dec 4 (Day 6):** Streamlit Frontend (Policy Upload, Ticket Submission, Copilot Review Queue, CX & Market Dashboard).
- **Dec 5 (Day 7 — Mandatory Rehearsal):** Full end-to-end committee demo rehearsal, bug fixes, presentation & Q&A prep.
- **Dec 6 (Submission):** Formal committee evaluation & live demonstration.

## 4. First End-to-End Acceptance Scenario
1. Staff logs into `TEN-DEMO-01` and uploads `01_sample_company_policy.md`/`.docx`.
2. Customer/Staff submits `TCK-1001` (`Pending` payment with `TX-9001`), `TCK-1003` (`Failed` + deducted), `TCK-1005`/`CALC-03` (Calculator), and `TCK-1009` (Prompt Injection).
3. Orchestrator routes deterministically, verifies provenance in `Response Handler`, blocks auto-send, and queues in `AWAITING_HUMAN_REVIEW`.
4. Staff approves/edits/escalates in Copilot UI → `Audit_Logs` & CX Dashboard update; Market Dashboard displays `05_demo_market_data.csv` with `is_live_data=false`.
