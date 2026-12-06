# Phase 0.6 – Product Scope Reconciliation

> **Status:** `PHASE 0.6 – SCOPE RECONCILIATION & DECISION PREPARATION – PENDING USER APPROVAL`  
> **Date:** 2026-11-28  
> **Authorization:** Documentation & decision preparation only. No implementation authorized.

---

## 1. Source-of-Truth Hierarchy Applied

1. **Original PRD** (`01_PRODUCT_REQUIREMENTS/FinTech_CX_Market_Intelligence_SaaS_PRD.pdf` / `PRD_extracted.txt`): Authoritative source for originally documented product requirements.
2. **Project Plan** (`05_PROJECT_PLAN_AND_TEAM/FinTech_CX_Market_Intelligence_Project_Plan_AR.docx`): Authoritative source for proposed execution plan, 4-member team responsibilities, 16-day schedule (28 Nov – 13 Dec 2026), and planned deliverables.
3. **FinPilot Technical Description** (`06_REFERENCE_DOCUMENTS/FinPilot_Technical_Description_AR_edited.docx`): Reference material only (not the project name or authoritative spec).
4. **Test Datasets** (`04_TEST_DATA/*` & `03_KNOWLEDGE_BASE_AND_RAG/*`): Evidence of intended test scenarios, not automatic authorization to expand product scope.
5. **Prior Architecture Discussions (V3.1 / V3.2 / V3.3)**: Unavailable in workspace (per `ARCHITECTURE_DOCUMENT_RECOVERY_REPORT.md`); cannot be used as verified inputs.

---

## 2. Explicit Source Differences (Without Silent Reconciliation)

| Area | Original PRD States | Project Plan States | FinPilot Reference / Test Data States | Conflict Type | Linked Decision |
|---|---|---|---|---|---|
| **Multi-Tenancy & Security** | Vertical B2B Multi-Tenant SaaS; `TenantID` scoping in relational DB & isolated Vector DB collections; AES-256 at rest, TLS 1.3 in transit; zero model training; Tenant Mgmt UI (PDF/JSON upload, API keys, chat widget scripts) | **Omitted** — no mention of `TenantID`, API keys, widget scripts, or multi-tenant isolation | FinPilot Sec 8 & 11 include `Organizations`, `Multi-Tenant Isolation`, RBAC, Audit Logs; Test Data has **no** multi-tenant tests | **Omission in Project Plan** | **ODP-001** |
| **Market Intelligence & Scraper** | Live Web Scraper (`BeautifulSoup, Playwright, Scrapy`) scrapes central bank rates, FX rates, competitor pricing; **updates dynamic knowledge context in Vector DB**; MVP Phase 2 links scraped context into query context | `Requests / BeautifulSoup`; explicitly **skippable** (Sec 10) with pre-collected/demo data (`05_demo_market_data.csv`, `is_live_data=false`); Member 4 prepares analytics for **Dashboard**, not Vector DB | FinPilot has **no** scraper; `05_demo_market_data.csv` has 4 competitor rows only (no central bank/FX rates) | **Direct Scope & Architecture Conflict** | **ODP-002** |
| **Agent Roster** | **4 Agents:** `Router / Intent`, `RAG Support`, `Financial Calculator`, `Escalation` | **6 Agents:** `Router / Intent`, `RAG`, `Customer Feedback`, `Financial Analysis / Calculator`, `Market Intelligence`, `Escalation / Review` | FinPilot uses 7 pipeline layers; Test Data (`02_support_tickets_test.*`) tests categories matching both + `Transaction Lookup` | **Structural Mismatch** | **ODP-003** |
| **Transaction Lookup** | **Not mentioned** in Pillar 3 or MVP Roadmap | Mentioned in Pipeline Step 6 (Backend retrieves transaction data if available) | FinPilot Sec 4–5 (`Business Data Retrieval`, read-only); `03_mock_transactions.csv` has 5 records linked to `TCK-1001..1004, 1011`; **missing contract/schedule table for `TCK-1004`** | **Present in Plan/Tests, Absent in PRD** | **ODP-004** |
| **Human-in-the-Loop (HITL)** | Chat widget testing (MVP Phase 3) + Escalation Agent hands off to human staff via Webhooks on negative sentiment | **Copilot mode:** human staff reviews/approves result before sending; no automatic financial actions in v1 | FinPilot Sec 12 & Policy Sec 5: **never** auto-send final reply or execute financial action; staff approves first | **Operational Mode Difference** | **ODP-005** |
| **Financial Calculator** | Deterministic Python code for **loans, installments, interest accruals, early repayment penalties** | Deterministic calculation for installment totals/remaining amounts from confirmed data | `04_calculator_test_cases.csv` uses **simple flat interest** (`P + P*r*m/12`) and `00_README_AR.md` explicitly warns formula is illustrative and unapproved; Policy Sec 3 says **no fixed early repayment fee** | **Formula & Scope Gap** | **ODP-006** |
| **RAG Engine & Vector DB** | Hybrid Search (`BM25` + dense) on `ChromaDB / FAISS / Qdrant`; single PDF in MVP Phase 1; PDF/JSON in Dashboard | Vector search on `PostgreSQL + pgvector` (or team tools) via `LangChain / LangGraph`; PDF/other formats | `01_sample_company_policy` exists only as `.docx` and `.md` (no `.pdf` yet) | **Tech Stack & Format Difference** | **ODP-001 / MVP Scope** |

---

## 3. Non-Transferable Team Boundaries

Per Project Plan Section 5 & user instructions:
- **Member 1 (User):** Owns RAG, Multi-Agent orchestration, RAG-agent integration, deterministic calculator tool logic, and AI evaluation. **Does NOT own** Member 4's web scraper implementation.
- **Member 2:** Owns Database, Backend APIs, data persistence, and service integration.
- **Member 3:** Owns Frontend UI and Interactive Dashboard.
- **Member 4:** Owns Market Data sourcing, Scraper (if built), data cleaning, and market analytics.
