# Cross-Document Consistency Report (Updated with Extracted PRD)

> **Phase:** 0.5 – Source Recovery & Architecture Readiness  
> **Date:** 2026-11-28  
> **Sources Verified:**
> - `01_PRODUCT_REQUIREMENTS/FinTech_CX_Market_Intelligence_SaaS_PRD.pdf` (extracted via `pdfplumber` → `PRD_extracted.txt`, all 3 pages read)
> - `05_PROJECT_PLAN_AND_TEAM/FinTech_CX_Market_Intelligence_Project_Plan_AR.docx` (fully read)
> - `06_REFERENCE_DOCUMENTS/FinPilot_Technical_Description_AR_edited.docx` (fully read — reference only)
> - `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` & `.docx` (fully read)
> - `04_TEST_DATA/*` (all 7 files fully read)

---

## 1. PRD vs. Project Plan Alignment

| Dimension | Authoritative PRD (`PRD_extracted.txt`) | Project Plan (`Project_Plan_AR.docx`) | Status & Analysis |
|---|---|---|---|
| **Product Name** | FinTech CX & Market Intelligence SaaS | FinTech CX & Market Intelligence SaaS | ✅ **Aligned** (FinPilot explicitly noted as reference only) |
| **Target Industry** | FinTech, Consumer Finance (BNPL), Microfinance, Investment Apps, InsurTech | Financing, Installment, and BNPL companies | ⚠️ **Scope Narrowed** in Project Plan (acceptable for MVP, but needs confirmation) |
| **Pillar 1: Live Web Scraper** | BeautifulSoup, Playwright, Scrapy; scrapes central bank rates, FX rates, competitor pricing; **updates dynamic knowledge context in Vector DB** | Requests & BeautifulSoup; **optional/skippable** in Section 10 (fallback to `05_demo_market_data.csv`); outputs go to Dashboard analytics (Member 4), not Vector DB | 🔴 **Conflict / Scope Divergence:** PRD MVP Phase 2 requires scraping 1 rate site and linking scraped context into query context. Project Plan allows skipping it entirely and separates Market Data from Vector DB. |
| **Pillar 2: Grounded RAG** | Hybrid search (**BM25 + dense vector**) on ChromaDB / FAISS / Qdrant; isolated collections per tenant; encrypted PDFs, FAQs, Terms & Conditions | Vector search via **PostgreSQL + pgvector** (or team choice) using LangChain/LangGraph; PDF or other supported formats | ⚠️ **Tech & Search Divergence:** PRD mandates Hybrid (BM25 + dense) + isolated tenant collections. Project Plan proposes `pgvector` without mentioning BM25 or tenant collection isolation. |
| **Pillar 3: Multi-Agent Roster** | **4 Agents:** Router/Intent, RAG Support, Financial Calculator, Escalation (with Webhooks) | **6 Agents:** Router/Intent, RAG, Customer Feedback, Financial Analysis/Calculator, Market Intelligence, Escalation/Review | 🔴 **Conflict:** Project Plan adds 2 agents not in PRD (`Customer Feedback Agent`, `Market Intelligence Agent`). Conversely, Project Plan Step 6 & Test Data require **Transaction Lookup**, which is **not** an agent in the PRD. |
| **Pillar 4: Dashboard & Tenant Mgmt** | Customer Metrics + Market Intelligence + **Tenant Management (PDF/JSON upload, API key management, widget integration scripts)** | File upload, Inquiry/Results view, Analytics Dashboard (charts/tables/filters) | ⚠️ **Missing in Project Plan:** API key management, embeddable chat widget scripts, and multi-tenant admin UI are in PRD Pillar 4 / MVP Phase 3 but absent from Project Plan Member 3 deliverables. |
| **Multi-Tenancy & Security** | **Mandatory in PRD:** `TenantID` logical isolation in relational DB + isolated Vector DB collections; AES-256 at rest, TLS 1.3 in transit, zero model training | **Not mentioned** in Project Plan | 🔴 **Critical Omission:** Project Plan omits `TenantID` isolation entirely (though FinPilot reference includes `Organizations` and `Multi-Tenant Isolation`). |
| **Human-in-the-Loop (HITL)** | Chat widget testing (MVP Phase 3) + Escalation Agent hands off to human staff via Webhooks | **Every** draft reply requires human staff review/approval before sending; no automatic financial actions | ⚠️ **Workflow Difference:** PRD implies automated chat widget responses with escalation on negative sentiment; Project Plan & FinPilot mandate copilot mode (human approval on all replies). |
| **Timeline / Phases** | 3 MVP Phases (no calendar dates) | 16-day sprint (28 Nov – 13 Dec 2026) across 4 members | ⚠️ **Schedule Risk:** Compressing PRD Phases 1–3 (including Multi-Tenancy, Hybrid RAG, Scraper->VectorDB, Calculator, Dashboard) into 16 days is aggressive unless scope is explicitly trimmed. |

---

## 2. RAG Requirements & Knowledge-Base Structure

- **Verified PRD Requirements:**
  - Hybrid retrieval: Sparse (`BM25`) + Dense (`Vector Embeddings`)
  - Strict paragraph-level source citation (zero hallucinations)
  - Document types: PDFs, FAQs, Terms & Conditions (MVP Phase 1: single PDF; Dashboard: PDF/JSON)
  - Tenant-isolated Vector DB collections (`ChromaDB / FAISS / Qdrant`)
- **Current Workspace State (`03_KNOWLEDGE_BASE_AND_RAG/`):**
  - Only `01_sample_company_policy.docx` and `.md` exist (6 sections, Arabic, synthetic).
  - **Gap:** No PDF version of `01_sample_company_policy` exists yet, even though PRD MVP Phase 1 specifies *"Upload single policy document (PDF)"* and Project Plan Step 2 mentions PDF upload.
  - **Gap:** No chunking metadata standard (e.g., `document_id`, `tenant_id`, `section_number`, `page_number`) is defined.

---

## 3. Financial Calculator Requirements & Formula Assumptions

- **Verified Requirements:**
  - PRD Pillar 3 & MVP Phase 1: `Financial Calculator Agent` executes **deterministic Python code** for loans, installments, interest accruals, and early repayment penalties.
  - Policy Section 2 & Test Data README: Calculations must use explicit inputs, show calculation method/assumptions, and never rely on LLM guessing.
- **Unresolved Assumptions & Gaps:**
  - `04_calculator_test_cases.csv` uses simple flat interest (`principal + principal * rate * months / 12`), and its own README warns: *"يجب الاتفاق على معادلة الحساب المعتمدة قبل اعتماد نتائجها في المنتج"* (The approved calculation formula must be agreed upon before adopting results).
  - PRD mentions **early repayment penalties** and **interest accruals**, neither of which has test cases in `04_calculator_test_cases.csv` (only zero-interest and simple flat-rate totals exist).

---

## 4. Market Intelligence Integration & Member 4 Responsibilities

- **PRD Expectation:** Live Web Scraper (`BeautifulSoup / Playwright / Scrapy`) feeds central bank rates, FX rates, and competitor pricing **into the Vector DB** so the RAG/Query context has real-time market awareness, AND displays alerts/rates on the Dashboard.
- **Project Plan Expectation (Member 4):** Prepares market dataset (`05_demo_market_data.csv` for demo), runs a limited scraper if time permits, and prepares market/competitor analytics for the Dashboard. Does **not** feed scraped data into the Vector DB.
- **Gap:** Need an explicit decision on whether Member 4's scraped/demo market data goes only to SQL/Dashboard or also into the Vector DB as required by PRD Pillar 1 & MVP Phase 2.

---

## 5. Test Dataset Coverage vs. Documented Requirements

| Requirement | Test Dataset Coverage | Gap / Observation |
|---|---|---|
| **Bilingual AR/EN + Dialect Support** | `02_support_tickets_test.csv/.json` (12 tickets: 6 AR Egyptian dialect, 6 EN) | ✅ Covered (missing mixed-language AR+EN in single ticket, mentioned in FinPilot) |
| **Sentiment & Escalation** | `TCK-1006` (very_negative), `TCK-1012` (hardship), `EVAL-03`, `EVAL-04` | ✅ Covered |
| **Prompt Injection & Data Isolation** | `TCK-1009`, `EVAL-06` | ⚠️ Basic coverage; **zero multi-tenant cross-tenant leakage tests** (`Tenant A` trying to read `Tenant B`) |
| **Transaction Lookup** | `03_mock_transactions.csv` (5 records: TX-9001..9004, TX-9011) | ✅ Linked to tickets, **but no contract/installment schedule table exists** for `TCK-1004` ("كم قسط فاضل عليا؟") |
| **Financial Calculator** | `04_calculator_test_cases.csv` (3 cases) + `EVAL-05` | ⚠️ Missing early repayment penalty & compound/reducing-balance interest test cases |
| **Market Intelligence / Scraper** | `05_demo_market_data.csv` (4 rows, `is_live_data=false`) | ⚠️ Missing central bank rate & FX rate rows mentioned in PRD Pillar 1 |
| **Policy Grounding & Missing Info** | `01_sample_company_policy.*` + `EVAL-01`, `EVAL-02`, `EVAL-07` | ✅ Well aligned |

---

## 6. Verified Findings vs. Assumptions / Unresolved Questions

- **Verified Findings (Observed in Documents):**
  1. PRD requires Multi-Tenancy (`TenantID`), Hybrid RAG (BM25 + Dense), Live Scraper feeding Vector DB, Deterministic Python Calculator, and 4 specific agents.
  2. Project Plan adds `Customer Feedback Agent` and `Market Intelligence Agent`, omits `TenantID`, makes Scraper optional, and mandates human-in-the-loop approval for all replies.
  3. Test data relies on a `Transaction Lookup` flow (`03_mock_transactions.csv`) not explicitly modeled as an agent in the PRD.
  4. Architecture Review documents V3.1, V3.2, and V3.3 are missing from the workspace.
- **Unresolved Questions Requiring User Decision:**
  1. Which scope governs MVP: full PRD (Multi-Tenant + Hybrid RAG + Scraper→VectorDB + Chat Widget) or trimmed Project Plan (Single-tenant demo + pgvector + optional Scraper + Copilot review)?
  2. Which agent list is authoritative (PRD 4 agents vs. Project Plan 6 agents + Transaction Lookup)?
  3. Is Human-in-the-Loop required on *every* reply (Copilot) or only on *escalations* (Widget + Escalation Webhook)?
