# Agent Roster & Team Responsibility Matrix (Final Pre-Approval Review)

> **Status:** `PHASE 0.6 – FINAL REVIEW PACKAGE – PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29  
> **Previous Version Preserved At:** `07_ARCHIVE/phase_0_6_pre_final_refinement/AGENT_ROSTER_AND_RESPONSIBILITY_MATRIX.md`

### Revision History
| Version | Date | Summary |
|---|---|---|
| v1.0 | 2026-11-28 | Initial roster and 4-member integration matrix |
| v1.1 | 2026-11-28 | Added workflow diagram & Response Handler (archived in `07_ARCHIVE/phase_0_6_pre_final_refinement/`) |
| v1.2 | 2026-11-29 | Added deterministic pre-screening, external tool authorization, typed provenance rules, and workflow state/failure transitions |

---

## 1. Hybrid Agent Roster, Security Boundaries & State Transitions (ODP-003)

### End-to-End Execution & State Flow
```
[RECEIVED] (Trusted tenant_id + auth_customer_id resolved by Backend)
     │
     ▼
[PRE_SCREENING] (Deterministic injection/pattern checks + untrusted-input isolation)
     │
     ▼
[ROUTING] (LLM Router: Language, Intent, Sentiment, Entities)
     │
     ├──► [TOOL_EXECUTION]
     │       ├── RAG Support Node (LLM + Hybrid Retrieval scoped by tenant_id)
     │       ├── Financial Calculator Tool (Deterministic Python Decimal)
     │       ├── Transaction Lookup Tool (Read-Only Backend API; external auth check)
     │       └── Market Data Read Tool (Read-Only PostgreSQL/API; timestamped)
     │
     └──► [ESCALATED] (Rule-based / Sentiment / Injection / Missing-Data Trigger)
             │
             ▼
[RESPONSE_VALIDATION] (Response Handler Node — Typed Provenance & Schema Gate)
     │  ├── Policy claims      ──► Must match retrieved doc_id + section_ref
     │  ├── Transaction facts  ──► Must match authorized Backend API result
     │  ├── Financial math     ──► Must match deterministic tool + formula metadata
     │  └── Market facts       ──► Must match timestamped record + is_live_data
     │
     ├── (Validation / Tool Failure) ──► [VALIDATION_FAILED / ESCALATED] (block unverified claims)
     │
     ▼
[AWAITING_HUMAN_REVIEW] (ODP-005 Copilot Gate: Staff reviews/edits/approves before send)
     │
     ▼
[APPROVED / REJECTED / ESCALATED_TO_SPECIALIST] ──► Audit_Logs + Dashboard Analytics
```

### Security & Provenance Rules
- **Prompt-Injection Defense:** Must **not** rely solely on the LLM Router. Combines deterministic pre-screening, strict system-vs-untrusted-user boundary, and hard tool-parameter allowlists outside LLM control.
- **External Tool Authorization:** `tenant_id` and `customer_id` permissions are enforced in Backend/tool code **outside model instructions**. Message text cannot authorize access to another customer's or tenant's data.
- **Failure Handling:** Tool timeouts, empty/conflicting results, or Response Handler provenance mismatches must transition to `VALIDATION_FAILED` / `ESCALATED` with `requires_human_review=true`—never fabricated answers.
- **Customer Feedback:** Remains a **Dashboard analytics capability** (Router sentiment/topic tags aggregated in SQL/Pandas), not a separate runtime LLM agent.

### Component Classification

| Component | PRD (4 Agents) | Project Plan (6 Agents) | Proposed Type | Workflow Role |
|---|---|---|---|---|
| **Router / Intent** | ✅ `Router / Intent` | ✅ `Router / Intent` | **Pre-Screening + LLM Node** | Language, intent, sentiment, entity extraction, injection screening. |
| **RAG Support** | ✅ `RAG Support` | ✅ `RAG Agent` | **Hybrid Retrieval + LLM Node** | Tenant-isolated BM25+dense retrieval with exact section citations. |
| **Financial Calculator** | ✅ `Financial Calculator` | ✅ `Financial Analysis / Calculator` | **Deterministic Python Tool** | `Decimal` arithmetic (`ROUND_HALF_UP`, 2 decimals); refuses unconfigured math. |
| **Transaction Lookup** | ❌ *(Omitted)* | ⚠️ Step 6 (Backend) | **Backend API Tool** | Read-only lookup with external `tenant_id` + `customer_id` auth check. |
| **Market Intelligence** | ❌ *(Scraper→VectorDB)* | ✅ `Market Intelligence` | **PostgreSQL Feed + Read Tool** | Member 4 data → Member 2 SQL/API → Dashboard & optional AI read tool. |
| **Customer Feedback** | ❌ *(Router+Dashboard)* | ✅ `Customer Feedback` | **Dashboard Analytics** *(No LLM agent)* | Aggregates Router sentiment/topic tags via SQL/Pandas on Dashboard. |
| **Human Escalation** | ✅ `Escalation` | ✅ `Escalation / Review` | **Rule-Based Workflow Node** | Routes sensitive/uncertain/failed cases with summary + missing info. |
| **Response Handler** | ⚠️ Implicit | ⚠️ Steps 8–9 | **Terminal Validation Gate** | Enforces typed provenance, JSON schema, and Copilot `requires_human_review`. |

---

## 2. Team Responsibility & Integration Matrix

> **Boundary Rule:** Member 4 owns Scraper and Market Data preparation. Member 1 does **NOT** own scraper implementation.

| Integration / Deliverable | Owner | Required Input | Expected Output | Dependencies | Required API / Data Contract | Acceptance Criteria |
|---|---|---|---|---|---|---|
| **1. Hybrid RAG & Document Indexing** | **Member 1 (User)** | Tenant policy docs + trusted `tenant_id` | Tenant-isolated embeddings + BM25 index + cited chunks | Member 2 (file storage & `tenant_id`) | `POST /ai/rag/index`, `rag_search(tenant_id, query, top_k)` | Passes `EVAL-01`, `EVAL-02`, `EVAL-07`; passes cross-tenant negative tests. |
| **2. Orchestration, Guardrails & Response Handler** | **Member 1 (User)** | `ticket_id`, trusted `tenant_id`, `auth_customer_id`, `customer_message` | Typed-provenance-validated JSON (`verified_facts[]`, `policy_references[]`, `draft_reply`, `requires_human_review`) | Member 2 (Transaction & Market read APIs) | `POST /ai/tickets/analyze` | Passes `TCK-1001..1012` & `EVAL-01..08`; blocks unverified claims & injection (`TCK-1009`, `EVAL-06`). |
| **3. Deterministic Financial Calculator Tool** | **Member 1 (User)** | `calculation_type`, `principal_egp`, `annual_rate_percent`, `months` / `installment_amount`, `count` | Exact total, indicative monthly amount, `formula_used`, `assumptions[]` or `UNSUPPORTED_OR_UNCONFIGURED_FORMULA` | ODP-006 approval | Internal Python tool `calculate(params)` | Passes `CALC-01..03` & `EVAL-05`; discloses rounding difference; refuses unconfigured math. |
| **4. Database, Auth & Core Backend APIs** | **Member 2** | Auth tokens, docs, tickets, AI outputs, mock transactions, market data | PostgreSQL tables (`tenant_id` scoped) + FastAPI REST endpoints + auth middleware | ODP-001, ODP-002, ODP-004 | `POST /api/tickets`, `GET /api/transactions/{id}`, `POST /api/documents`, `POST /api/responses/{id}/review`, `GET /api/market-data` | Server-side `tenant_id` & `customer_id` enforcement; OpenAPI docs; `Audit_Logs` persistence. |
| **5. Frontend UI & Interactive Dashboard** | **Member 3** | Backend REST APIs | Policy Upload, Copilot Review Queue (Approve/Edit/Escalate), Dashboard (CX Feedback + Market Intelligence) | Member 2 (APIs); Member 4 (market metrics via Member 2) | `GET /api/dashboard/metrics`, `GET /api/market-data`, `POST /api/tickets` | Staff reviews/approves every draft; Dashboard displays `is_live_data` badge. |
| **6. Market Data, Scraper & Analytics** | **Member 4** | Target sources or `05_demo_market_data.csv` | Cleaned structured market dataset (`captured_at`, `source_url`, `is_live_data`) + competitor analytics (plus optional unstructured market docs) | ODP-002 decision; Member 2 (`market_data` ingestion) | `market_data` schema + `GET /api/market-data` | Accurate `captured_at`, `source_url`, `is_live_data`; Dashboard comparisons render cleanly. |
