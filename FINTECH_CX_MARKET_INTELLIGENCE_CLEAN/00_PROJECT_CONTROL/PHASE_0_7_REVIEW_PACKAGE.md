# Phase 0.7 – Review Package

> **Phase 0.6 Status:** `PHASE 0.6 – APPROVED / CLOSED`  
> **Phase 0.7 Status:** `PHASE 0.7 – AUTHORIZED (DELIVERABLES COMPLETE — PENDING USER REVIEW)`  
> **Phase 1 Status:** `PHASE 1 – NOT AUTHORIZED / PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29

---

## 1. Phase 0.7 Deliverables Produced

| Deliverable | Path | Purpose |
|---|---|---|
| **API & JSON Contracts v1.0** | `00_PROJECT_CONTROL/API_AND_JSON_CONTRACTS_V1.md` | Finalized schemas, trusted auth/`tenant_id` propagation, standardized errors, ownership, and dependencies for all 5 minimum contracts. |
| **Tech Stack Benchmark Report** | `00_PROJECT_CONTROL/TECH_STACK_BENCHMARK_REPORT.md` | Documents environment audit, executed offline sparse retrieval benchmark (`1/5` recall, cross-lingual & Section-6 distraction findings), blocked live LLM/VectorDB tests, and reproducible protocol. |
| **Phase 0.7 Review Package** | `00_PROJECT_CONTROL/PHASE_0_7_REVIEW_PACKAGE.md` | This summary of traceability, remaining decisions, and Phase 1 gate prerequisites. |

---

## 2. Traceability to Approved Phase 0.6 Decisions

| Phase 0.6 Decision | How Enforced in Phase 0.7 Contracts |
|---|---|
| **ODP-001 (Option B – Day-1 `tenant_id` Isolation)** | Contracts 1–5 enforce server-resolved `tenant_id` via auth/internal service headers; client-supplied `tenant_id` is never trusted. |
| **ODP-002 (Option B – Dual-Path Market Data)** | Contract 4 defines PostgreSQL `market_data` schema (`captured_at`, `source_url`, `is_live_data`) for Member 4 → Member 2 → Members 1 & 3; Contract 1 supports `market_doc` if unstructured docs are indexed. |
| **ODP-003 (Option B – Hybrid Architecture & Response Handler)** | Contract 2 (`POST /ai/tickets/analyze`) enforces typed `provenance` on `verified_facts[]`, deterministic `calculation_result`, `escalation_info`, and `VALIDATION_FAILED` fallback. |
| **ODP-004 (Option B1 – Transaction Lookup)** | Contract 3 (`GET /internal/transactions/{id}`) enforces `X-Tenant-ID` and `X-Actor-Customer-ID` ownership checks outside LLM control. |
| **ODP-005 (Option B – Copilot Mode)** | Contract 2 sets `requires_human_review: true` and `block_auto_reply: true`; Contract 5 requires `POST /api/responses/{id}/review` before any outbound send. |
| **ODP-006 (Option A – Limited Deterministic Calculator)** | Contract 2 `calculation_result` separates `exact_total_egp`, `indicative_monthly_egp`, `rounded_installments_sum_egp`, and `rounding_difference_egp` with `formula_used` & `assumptions[]`. |

---

## 3. Remaining Decisions Required Before Phase 1

1. **Contract Sign-Off:** User + Members 1–4 confirm `API_AND_JSON_CONTRACTS_V1.md` (Contracts 1–5).
2. **Tech Stack Selection (`PENDING`):**
   - **LLM Provider:** `Gemini API` vs. `OpenAI API` (supply API keys to run live benchmark on `EVAL-01..08` & `TCK-1001..1012`).
   - **Vector DB:** `PostgreSQL + pgvector` vs. `Qdrant / ChromaDB` (with multilingual embeddings + BM25/FTS).
   - **Frontend Framework:** `React.js / Next.js` vs. `Streamlit` (confirm Member 3 capacity).
3. **Test Artifact Authorization (`PENDING`):**
   - Authorize creating `07_mock_contracts_demo.csv` (for `TCK-1004`).
   - Authorize exporting `01_sample_company_policy.pdf` (for MVP Phase 1 PDF upload).
4. **Historical Architecture Docs Waiver (`W1` vs. `W2`):** Confirm formal waiver of missing V3.1–V3.3 documents if not already implied by Phase 0.6 closure.
5. **Explicit Phase 1 Authorization:** Required before writing any application code, database migrations, or integrations.
