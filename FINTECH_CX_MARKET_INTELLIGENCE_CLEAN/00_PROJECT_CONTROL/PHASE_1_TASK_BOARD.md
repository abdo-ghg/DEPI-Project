# Phase 1 Task Board

> **Updated:** 2026-11-29 | **Deadline:** Dec 6, 2026 (Rehearsal: Dec 5)

| ID | Task | Owner | Dependencies | Status |
|---|---|---|---|---|
| **T1.1** | Scaffold `src/` & `tests/` structure + config | Member 1 & 2 | Phase 0.7 Contracts | `IN_PROGRESS` |
| **T1.2** | DB models (`tenant_id` on all tables) + seed `03_mock_transactions.csv` & `05_demo_market_data.csv` | Member 2 | `ODP-001`, `ODP-004` | `IN_PROGRESS` |
| **T1.3** | Deterministic Python `Decimal` Calculator (`CALC-01..03`, `EVAL-05`, refusal of penalties) | Member 1 | `ODP-006` | `IN_PROGRESS` |
| **T1.4** | Document ingestion (MD/DOCX/PDF) + tenant-isolated Hybrid RAG retriever | Member 1 | `ODP-001`, `T1.2` | `IN_PROGRESS` |
| **T1.5** | Pre-screening + Hybrid Orchestrator + `Response Handler` typed provenance gate | Member 1 | `T1.3`, `T1.4` | `PENDING` |
| **T1.6** | FastAPI REST APIs (Contracts 1–5) + trusted auth/`tenant_id` + `Audit_Logs` | Member 2 | `T1.2`, `T1.5` | `PENDING` |
| **T1.7** | Market Data ingestion & competitor analytics (`is_live_data` badged; optional scraper) | Member 4 | `T1.2` | `PENDING` |
| **T1.8** | Streamlit Frontend: Policy Upload, Ticket Intake, Copilot Review UI, CX & Market Dashboard | Member 3 | `T1.6`, `T1.7` | `PENDING` |
| **T1.9** | Automated test suite (`TCK-1001..1012`, `EVAL-01..08`, `CALC-01..03`, cross-tenant tests) | Member 1 & 2 | `T1.5`, `T1.6` | `PENDING` |
| **T1.10** | Full committee rehearsal, presentation deck & technical Q&A prep | All 4 Members | `T1.8`, `T1.9` | `PENDING (Dec 5)` |
