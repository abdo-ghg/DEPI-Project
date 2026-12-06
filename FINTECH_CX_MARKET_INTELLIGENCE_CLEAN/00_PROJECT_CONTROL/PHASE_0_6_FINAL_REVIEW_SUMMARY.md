# Phase 0.6 – Final Review Summary

> **Status:** `PHASE 0.6 – FINAL REVIEW PACKAGE – PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29  
> **Scope:** Documentation & decision preparation only. **No code, DB, API, test dataset, or Phase 1 work has been started.**

---

## 1. Final Proposed Decisions (ODP-001 to ODP-006 — All `PENDING`)

| Decision ID | Proposed Option | Core Summary | Approval |
|---|---|---|---|
| **ODP-001** | **Option B** | Mandatory Day-1 `tenant_id` isolation across trusted server auth resolution, PostgreSQL, Vector DB, Backend APIs, AI service propagation, and cross-tenant security tests; defer API key UI & external JS widget scripts. | `PENDING` |
| **ODP-002** | **Option B** | Dual-path Market Intelligence: structured rates in PostgreSQL (Member 2 DB/API, Member 4 scraper/data, Member 1 read-only AI tool); unstructured market docs in Vector DB/RAG if ingested. | `PENDING` |
| **ODP-003** | **Option B** | Hybrid Architecture: deterministic pre-screening + LLM Router & RAG; deterministic Calculator/Transaction/Market tools with externalized auth; rule-based Escalation; Response Handler typed provenance validation gate; Customer Feedback as Dashboard analytics. | `PENDING` |
| **ODP-004** | **Option B1** | Deterministic read-only Backend `Transaction Lookup` tool enforcing trusted `tenant_id` + `customer_id` ownership verification; proposed synthetic `contracts` schema documented for `TCK-1004` (file not created yet). | `PENDING` |
| **ODP-005** | **Option B** | **Copilot Mode:** Mandatory human approval before every final outbound reply (Policy Sec 5 & Project Plan Step 9/Sec 8) + additional risk-based escalation for sensitive/uncertain cases (Policy Sec 4). | `PENDING` |
| **ODP-006** | **Option A** | Limited deterministic Python `Decimal` (`ROUND_HALF_UP`, 2 decimals) for simple flat-rate & multiplication; distinguishes exact total (`10,833.33`) vs. indicative monthly (`1,083.33`, `10× = 10,833.30`); refuses unconfigured penalties/accruals/reconciled schedules. | `PENDING` |

---

## 2. Remaining Open Decisions

1. **Historical Architecture Docs (V3.1–V3.3):** Provide missing files (`Option W1`) or formally waive them (`Option W2`) per `REMAINING_BLOCKERS.md`.
2. **MVP Scope Baseline:** Approve `Option 2` (or specify modifications) in `MVP_SCOPE_OPTIONS.md`.
3. **Technical Stack (`TECHNICAL_STACK_COMPARISON.md` — all `PENDING`):**
   - LLM Provider: `Gemini API` vs. `OpenAI API` (after keys & `EVAL-01..08` / `TCK-1001..1012` benchmark).
   - Vector DB: `ChromaDB / Qdrant / FAISS` vs. `PostgreSQL + pgvector` (+ BM25).
   - Frontend: `React.js / Next.js` vs. `Streamlit`.
4. **Proposed Test Artifacts (Not Yet Created):** Authorize creating `07_mock_contracts_demo.csv` (for `TCK-1004`) and exporting `01_sample_company_policy.pdf` (for MVP Phase 1 PDF upload).

---

## 3. PRD Deviations Requiring Explicit Approval

1. **Multi-Tenancy UI Deferral (ODP-001):** Deferring self-service API key management UI & embeddable JS chat widget scripts to Post-MVP (while keeping Day-1 `tenant_id` data/auth isolation).
2. **Scraper → Vector DB Sync (ODP-002):** Storing structured competitor pricing in PostgreSQL instead of auto-syncing into the Vector DB.
3. **Agent Roster & Transaction Lookup (ODP-003 / ODP-004):** Adding read-only Transaction Lookup (absent in PRD Pillar 3) and implementing Calculator/Market as deterministic/API tools rather than standalone LLM agents.
4. **Copilot Mode vs. Auto-Reply Widget (ODP-005):** Requiring human approval on every outbound reply per Policy Sec 5 instead of autonomous chat-widget replies.
5. **Calculator Scope (ODP-006):** Deferring interest accruals, reducing-balance amortization, reconciled schedules, and early repayment penalty formulas until business rules are supplied.

---

## 4. Technical Risks

- **Security Boundary Risk:** Relying on Vector DB metadata filtering alone without collection isolation / RLS / external auth checks risks cross-tenant leaks.
- **Prompt Injection Risk:** Relying solely on an LLM Router without deterministic pre-screening and externalized tool authorization risks unauthorized data access (`TCK-1009`, `EVAL-06`).
- **Schedule Risk (16-Day Sprint):** Compressing multi-tenant setup, Hybrid RAG, Copilot UI, and Dashboard into 28 Nov – 13 Dec (freeze 11 Dec) is tight; requires rapid stack confirmation and contract freeze.
- **Qualitative-Only Stack Comparison:** LLM and Vector DB performance on Egyptian Arabic dialect has not yet been empirically benchmarked.

---

## 5. Team Dependencies

- **Member 1 (User):** Depends on Member 2 for `tenant_id`-scoped Transaction & Market read APIs, and on ODP-006 / Tech Stack decisions before building RAG, agents, and `Decimal` calculator.
- **Member 2 (Backend/DB):** Depends on ODP-001 (`tenant_id` schema), ODP-002 (`market_data` table), ODP-004 (`transactions` + `contracts` schema), and Member 1's AI service JSON contract.
- **Member 3 (Frontend/Dashboard):** Depends on Member 2's OpenAPI endpoints, ODP-005 (Copilot Review UI), and Member 4's market metrics.
- **Member 4 (Market Data/Scraper):** Depends on ODP-002 (`market_data` schema) and Member 2's ingestion endpoint/table; owns scraper & analytics independently of Member 1.

---

## 6. Exact User Approvals Required Before Phase 1

To establish an approved architecture baseline and authorize Phase 0.7 (API/JSON contract finalization) or Phase 1:
1. Approve or modify **ODP-001 through ODP-006** (and the **5 PRD deviations** listed in Section 3).
2. Select **Option W1** (provide V3.1–V3.3) or **Option W2** (formal historical waiver).
3. Approve **MVP Scope Option 2** (or specify adjustments).
4. Confirm **Tech Stack** evaluation plan / team inputs (`TECHNICAL_STACK_COMPARISON.md`).
5. Explicitly authorize (or decline) generating the synthetic `contracts` CSV and `.pdf` policy copy.
