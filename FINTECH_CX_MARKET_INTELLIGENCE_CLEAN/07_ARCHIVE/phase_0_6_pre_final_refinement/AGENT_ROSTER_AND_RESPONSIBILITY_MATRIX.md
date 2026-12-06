# Agent Roster & Team Responsibility Matrix (Refined)

> **Status:** `PHASE 0.6 – REFINED DECISION PACKAGE – PENDING USER APPROVAL`  
> **Date:** 2026-11-28  
> **Note:** Proposed architecture and contracts pending user sign-off on ODP-001 through ODP-006.

---

## 1. Hybrid Agent Roster & Workflow Position (ODP-003)

### End-to-End Execution Flow
```
Ticket / Query (with tenant_id)
        │
        ▼
[1. Router / Intent Node]  (LLM: Language, Intent, Sentiment, Entities, Prompt-Injection Guard)
        │
        ├──► [2a. RAG Support Node]        (LLM + Hybrid Retrieval scoped by tenant_id)
        ├──► [2b. Financial Calculator]    (Deterministic Python Decimal Tool)
        ├──► [2c. Transaction Lookup]      (Read-Only Backend API Tool)
        ├──► [2d. Market Data Read Tool]   (Read-Only PostgreSQL/API Tool)
        └──► [2e. Human Escalation Node]   (Rule-Based Risk/Missing-Info Trigger)
                    │
                    ▼
[3. Response Handler Node]  (Terminal Validation & Formatting Gate: Citation Check, JSON Schema, HITL/Escalation Flags)
        │
        ▼
Backend Persistence (AI_Responses, Audit_Logs) ──► Review UI / Dashboard (including Customer Feedback Analytics)
```

### Component Classification

| Component | PRD (4 Agents) | Project Plan (6 Agents) | Recommended Type | Workflow Role & Rationale |
|---|---|---|---|---|
| **Router / Intent** | ✅ `Router / Intent Agent` | ✅ `Router / Intent Agent` | **LLM-Driven Node** | Entry point: detects language (`ar`/`en`), classifies intent, extracts entities (`transaction_id`, numbers), scores sentiment/risk, screens prompt injection. |
| **RAG Support** | ✅ `RAG Support Agent` | ✅ `RAG Agent` | **Hybrid Retrieval + LLM Synthesis Node** | Queries tenant-isolated policy index (BM25 + dense) and returns grounded snippets + exact section citations. |
| **Financial Calculator** | ✅ `Financial Calculator Agent` | ✅ `Financial Analysis / Calculator Agent` | **Deterministic Python Tool** *(Not an LLM agent)* | Executes `Decimal` arithmetic (`ROUND_HALF_UP`, 2 decimals) for approved simple flat-rate & multiplication formulas; refuses unconfigured math. |
| **Transaction Lookup** | ❌ *(Omitted)* | ⚠️ Step 6 (Backend) | **Backend API Integration Tool** *(Not an LLM agent)* | Read-only REST/DB lookup scoped by `tenant_id` and `customer_id`. |
| **Market Intelligence** | ❌ *(Pillar 1 Scraper→VectorDB)* | ✅ `Market Intelligence Agent` | **Backend/SQL Data Feed + Optional Read Tool** | Member 4 delivers structured market data to PostgreSQL for Dashboard; AI reads via read-only API if queried. |
| **Customer Feedback** | ❌ *(Router + Dashboard)* | ✅ `Customer Feedback Agent` | **Dashboard Analytics Capability** *(NOT an LLM agent)* | Per-ticket sentiment & topic tags are produced by Router and stored in DB; trends/top complaints are aggregated via SQL/Pandas on the Dashboard. |
| **Human Escalation** | ✅ `Escalation Agent` | ✅ `Escalation / Review Agent` | **Rule-Based Workflow Node** | Triggers on hardship, failed-payment dispute, extreme anger, prompt injection, conflicting/missing data; packages summary + reason + missing info. |
| **Response Handler** | ⚠️ Implicit | ⚠️ Steps 8–9 | **Terminal Validation & Formatting Node** | Sits **after** all tool/agent/escalation branches and **before** Backend/UI return. Enforces JSON schema, verifies all citations exist in retrieved chunks, and attaches HITL/escalation flags. |

---

## 2. Team Responsibility & Integration Matrix

> **Boundary Rule:** Member 4 owns the Scraper and Market Data preparation. Member 1 does **NOT** own scraper implementation.

| Integration / Deliverable | Owner | Required Input | Expected Output | Dependencies | Required API / Data Contract | Acceptance Criteria |
|---|---|---|---|---|---|---|
| **1. Document Ingestion & Hybrid RAG Pipeline** | **Member 1 (User)** | Tenant policy docs + `tenant_id` | Chunked embeddings + BM25 index + grounded retrieval with `section_ref` | Member 2 (file storage & `tenant_id` metadata) | `POST /ai/rag/index`, `rag_search(tenant_id, query, top_k)` → `{chunks[], citations[]}` | Passes `EVAL-01`, `EVAL-02`, `EVAL-07`; 0 uncited claims; strict `tenant_id` isolation. |
| **2. Multi-Agent Orchestration & Response Handler** | **Member 1 (User)** | `ticket_id`, `tenant_id`, `customer_message`, `transaction_id` (optional) | Validated JSON (`ticket_category`, `priority`, `case_summary`, `verified_facts[]`, `policy_references[]`, `draft_reply`, `requires_human_review`) | Member 2 (Transaction & Market read APIs) | `POST /ai/tickets/analyze` | Passes `TCK-1001..1012` & `EVAL-01..08`; resists prompt injection (`TCK-1009`, `EVAL-06`). |
| **3. Deterministic Financial Calculator Tool** | **Member 1 (User)** | `calculation_type`, `principal_egp`, `annual_rate_percent`, `months` / `installment_amount`, `count` | `result_value`, `formula_used`, `assumptions[]` or `UNSUPPORTED_OR_UNCONFIGURED_FORMULA` | ODP-006 approval | Internal Python tool `calculate(params)` | Passes `CALC-01..03` & `EVAL-05`; uses `Decimal` 2-decimal rounding; refuses unconfigured penalty math. |
| **4. Database Schema, Auth & Core Backend APIs** | **Member 2** | Tenant config, uploaded docs, tickets, AI outputs, mock transactions | PostgreSQL tables (all with `tenant_id`) + FastAPI REST endpoints + auth middleware | ODP-001 & ODP-004 decisions | `POST /api/tickets`, `GET /api/transactions/{id}`, `POST /api/documents`, `POST /api/responses/{id}/review` | All endpoints enforce `tenant_id` & `customer_id` scoping; OpenAPI docs; audit log records approvals. |
| **5. Frontend UI & Interactive Dashboard** | **Member 3** | Backend REST APIs | UI screens: Policy Upload, Ticket/Review Screen, Interactive Dashboard (Customer Feedback + Market Intelligence) | Member 2 (Backend APIs); Member 4 (market metrics via Member 2) | `GET /api/dashboard/metrics`, `GET /api/market-data`, `POST /api/tickets` | Staff can upload policy, submit ticket, review AI draft + sources, and view Dashboard with `is_live_data` badge. |
| **6. Market Data, Scraper & Competitor Analytics** | **Member 4** | Target sources or `05_demo_market_data.csv` | Cleaned market dataset (`source_name, product, rate_percent, fee_egp, captured_at, source_url, is_live_data`) + competitor analytics | ODP-002 decision; Member 2 (`market_data` table/API) | `market_data` schema + `GET /api/market-data` | Every row carries `captured_at`, `source_url`, and accurate `is_live_data` flag; Dashboard renders comparisons. |
