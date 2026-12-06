# Phase 0.5 Blockers & Architecture Readiness Recommendation

> **Phase:** 0.5 – Source Recovery & Architecture Readiness  
> **Date:** 2026-11-28  
> **Status:** `PHASE 0.5 – SOURCE RECOVERY & ARCHITECTURE READINESS – PENDING USER REVIEW`

---

## 1. Updated Blockers Register

### 🔴 Critical Blockers (Must Resolve Before Phase 1 Implementation)

| ID | Blocker | Evidence | Impact |
|---|---|---|---|
| **BLK-C1** | **Architecture Review Documents (V3.1, V3.2, V3.3) Missing** | Recursive workspace search found 0 architecture review files. | Cannot complete V3.3 architecture review or verify prior architecture decisions. |
| **BLK-C2** | **PRD vs. Project Plan Scope Conflict** | PRD mandates Multi-Tenancy (`TenantID`), Hybrid RAG (BM25 + dense), Scraper→VectorDB, Chat Widget, and 4 agents. Project Plan omits Multi-Tenancy, uses `pgvector`, makes Scraper optional, and defines 6 agents + Copilot mode. | Team members (1–4) will build incompatible components without a single approved MVP scope baseline. |
| **BLK-C3** | **Undefined Agent Inter-Operation Contracts** | Neither PRD nor Project Plan defines JSON schemas between Router, RAG, Calculator, Transaction Lookup, Escalation, and Response Handler. | Blocks integration between Member 1 (AI), Member 2 (Backend), and Member 3 (Frontend). |

### 🟡 Medium-Priority Blockers

| ID | Blocker | Evidence | Impact |
|---|---|---|---|
| **BLK-M1** | **Transaction Lookup & Contract Data Gap** | `TCK-1004` and Policy Sec 2 require contract/installment schedule data, and tickets use `03_mock_transactions.csv`, but PRD Pillar 3 omits Transaction Lookup and no contract dataset exists. | Installment inquiry workflow (`TCK-1004`) cannot be fully tested end-to-end. |
| **BLK-M2** | **Calculator Formula Not Formally Approved** | `04_calculator_test_cases.csv` / `00_README_AR.md` explicitly state the simple flat formula is illustrative only and must be agreed upon. PRD also mentions accruals & early repayment penalties. | Calculator Agent outputs may not match business expectations. |
| **BLK-M3** | **Human-in-the-Loop (HITL) Mode Ambiguity** | Project Plan & FinPilot mandate human approval on **every** reply (Copilot); PRD MVP Phase 3 mentions **chat widget testing** with Escalation Agent webhooks. | Affects UI design (Member 3) and Backend state machine (Member 2). |
| **BLK-M4** | **LLM Provider & Vector DB Choice Unresolved** | PRD lists `ChromaDB / FAISS / Qdrant` + `ASP.NET Core 8 / FastAPI`; Project Plan lists `PostgreSQL + pgvector` + `FastAPI`; FinPilot lists `Gemini or OpenAI`. | Affects infrastructure setup, cost, and privacy compliance (`Zero model training`). |

### 🟢 Low-Priority Blockers

| ID | Blocker | Evidence | Impact |
|---|---|---|---|
| **BLK-L1** | **Policy Document Format for MVP Phase 1** | `01_sample_company_policy` is `.docx` and `.md`, while PRD MVP Phase 1 specifies uploading a `PDF`. | Minor — DOCX can be converted to PDF or parser can support DOCX/MD. |
| **BLK-L2** | **Market Data & Mixed-Language Test Coverage** | `05_demo_market_data.csv` lacks central bank/FX rates (PRD Pillar 1); no `TCK-*` tests mixed AR+EN or Market Intelligence queries; no multi-tenant isolation test cases exist. | Reduces automated acceptance coverage. |

---

## 2. Architecture Readiness Recommendation

**Recommendation: ⛔ DO NOT START PHASE 1 IMPLEMENTATION YET.**

The workspace is **NOT architecture-ready** for Phase 1 coding because:
1. **Architecture Review V3.1, V3.2, and V3.3 are missing** from the workspace and must be recovered first.
2. **Core scope & architectural conflicts** exist between the authoritative PRD and the Project Plan (Multi-Tenancy, Hybrid RAG vs. `pgvector`, Scraper→VectorDB vs. Dashboard-only, 4 vs. 6 agents, Copilot vs. Widget).
3. **Inter-agent and Backend/Frontend JSON contracts** are not yet defined.

### Recommended Immediate Next Steps (Documentation Only)
1. **User:** Provide Architecture Review V3.1, V3.2, and V3.3 (if available) so they can be placed in `02_ARCHITECTURE_AND_DESIGN/` and reviewed.
2. **User Decision:** Confirm the authoritative MVP baseline (PRD full scope vs. Project Plan trimmed sprint scope) and resolve `BLK-C2`, `BLK-M1`, `BLK-M2`, `BLK-M3`, `BLK-M4`.
3. **Phase 0.6 (After Review):** Draft and sign off the unified API & Agent JSON Contracts before authorizing Member 1–4 to write Phase 1 code.
