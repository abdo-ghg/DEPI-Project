# Architecture Decision Register (Final Pre-Approval Review — ODP-001 to ODP-006)

> **Status:** `PHASE 0.6 – FINAL REVIEW PACKAGE – PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29  
> **Rule:** Recommendations are proposals only. **All decisions remain `PENDING` until explicit user approval.**  
> **Previous Version Preserved At:** `07_ARCHIVE/phase_0_6_pre_final_refinement/ARCHITECTURE_DECISION_REGISTER.md`

### Revision History
| Version | Date | Summary |
|---|---|---|
| v1.0 | 2026-11-28 | Initial ODP-001 to ODP-006 decision register |
| v1.1 | 2026-11-28 | Refined ODP-001..006 (archived in `07_ARCHIVE/phase_0_6_pre_final_refinement/`) |
| v1.2 | 2026-11-29 | Final pre-approval refinements: security boundary clarifications (ODP-001/003/004), dual-path ownership (ODP-002), Copilot Mode recommendation (ODP-005), CALC-03 rounding distinction (ODP-006) |

---

## ODP-001 – Multi-Tenancy (Retain Option B)

### Evidence & Source Comparison
- **Original PRD (Sec 1, Pillar 2, Pillar 4, Sec 5, MVP Phase 3):** Defines product as *"Vertical B2B SaaS (Multi-Tenant)"*, mandating logical `TenantID` separation across relational DBs, isolated Vector DB collections, AES-256 at rest, TLS 1.3 in transit, zero model training, API key management, and widget integration scripts.
- **Project Plan:** Omits `TenantID`, API key management, and widget scripts entirely.
- **FinPilot Reference (Sec 8 & 11):** Models `Organizations` and `Multi-Tenant Isolation` with RBAC and `Audit_Logs`.

### Mandatory Day-1 Tenant Isolation Architecture (Under Proposed Option B)
1. **Trusted Tenant Context Resolution:** `tenant_id` must be resolved strictly on the server from authenticated credentials (JWT session / verified API key / auth middleware), **never** trusted from unverified client payloads, query parameters, or customer message text.
2. **Backend Authorization Enforcement:** Every Backend endpoint must enforce `tenant_id` ownership checks in middleware/service layers and scope all PostgreSQL queries (and/or Row-Level Security policies) by `tenant_id`.
3. **AI Service Tenant-Context Propagation:** Every call from Backend to the AI orchestration service (`/ai/tickets/analyze`, `/ai/rag/index`) and every downstream tool invocation (RAG, Transaction Lookup, Calculator, Market Read) must propagate and verify the trusted `tenant_id`.
4. **Vector Retrieval Isolation:** Per-tenant collections/namespaces (e.g., Qdrant/ChromaDB collections) are preferred; if a shared vector index is used (e.g., `pgvector`), a mandatory retrieval wrapper must inject `tenant_id` filtering outside LLM control.
5. **Why Metadata Filtering Alone Is Not a Complete Security Boundary:** Metadata filtering on a shared vector index can be bypassed by query-builder bugs, missing filter arguments, ORM misconfigurations, or prompt-injected filter overrides. Therefore, metadata filtering must be paired with server-side auth resolution, dedicated tool wrappers outside LLM control, DB-level RLS/collection separation, and automated cross-tenant negative tests.
6. **Cross-Tenant Security Testing:** Before any multi-tenant release, automated negative tests must verify that Tenant A cannot retrieve Tenant B's policy chunks, tickets, analyses, or transactions—including via prompt-injection attempts (`TCK-1009`, `EVAL-06`).

### Trade-Offs
- **Deferred (Post-MVP):** Self-service API key rotation UI and external embeddable JS chat widget scripts (PRD Pillar 4).
- **Security Implication:** Deferring self-service widget/API-key UIs does not weaken data isolation provided all 4 enforcement layers and cross-tenant tests are active from Day 1.

### Decision Matrix — ODP-001

| Field | Value |
|---|---|
| **Decision ID** | `ODP-001` |
| **Conflicting sources** | Original PRD (Sec 1, Pillar 2, Pillar 4, Sec 5, MVP Phase 3) vs. Project Plan (omits multi-tenancy) |
| **Existing requirements** | PRD: Mandatory `TenantID` relational & Vector DB isolation, API key mgmt, widget scripts. Project Plan: Single-workspace demo. |
| **Available options** | **Option A:** Full PRD Multi-Tenancy (DB + Vector + API keys + Widget UI).<br>**Option B:** Mandatory Day-1 `tenant_id` isolation across trusted auth resolution, PostgreSQL, Vector DB, Backend APIs, and AI Service propagation + cross-tenant tests; defer self-service API key UI & external JS widget scripts.<br>**Option C:** Single-tenant MVP only. |
| **Advantages** | **B:** Prevents cross-tenant data leaks and costly DB/Vector rewrites while keeping MVP scope focused. |
| **Disadvantages** | **B:** Defers PRD Pillar 4 API key & external widget UI to Post-MVP. |
| **MVP impact** | Moderate schema/middleware discipline from Day 1; avoids major refactoring later. |
| **Technical dependencies** | Member 2 (trusted auth middleware, PostgreSQL `tenant_id` schema/RLS); Member 1 (AI service `tenant_id` propagation, isolated Vector retrieval, cross-tenant tests); Member 3 (tenant-scoped login/context). |
| **Recommendation** | **Option B** (Mandatory 4-layer Day-1 `tenant_id` isolation + cross-tenant security tests). |
| **User approval** | `PENDING` |

---

## ODP-002 – Market Intelligence Architecture (Retain Dual-Path Option B)

### Evidence & Source Comparison
- **Original PRD (Pillar 1 & MVP Phase 2):** Live Web Scraper (`BeautifulSoup, Playwright, Scrapy`) monitors central bank interest rate announcements, FX rates, and competitor pricing structures, and *"Automatically updates the dynamic knowledge context in the Vector DB for real-time awareness."*
- **Project Plan (Sec 5 & Sec 10):** Assigns Market Data + limited Scraper + Analytics to **Member 4**; explicitly allows skipping Live Web Scraper in favor of pre-collected/demo datasets (`05_demo_market_data.csv`, `is_live_data=false`) for the Dashboard.

### Dual-Path Storage, Retrieval & Ownership Boundaries
1. **Structured Market Data → PostgreSQL:**
   - *Data:* Tabular competitor rates, fees, FX snapshots (`05_demo_market_data.csv`: `source_name, product, rate_percent, fee_egp, captured_at, source_url, is_live_data`).
   - *Retrieval:* Direct SQL/REST queries for Interactive Dashboard charts/comparisons + read-only structured API tool for AI-agent comparison queries (preventing numeric hallucination in Vector DB).
2. **Unstructured Market Documents → Vector DB / RAG:**
   - *Data:* Narrative market/regulatory documents (e.g., central bank announcements, policy PDFs) if collected.
   - *Retrieval:* Hybrid RAG with mandatory `source_url`, `captured_at`, and `is_live_data` metadata. *(Optional in MVP if only structured competitor CSV is supplied).*
3. **Clear Team Ownership:**
   - **Member 4:** Owns web scraper implementation (if built), data sourcing, cleaning, and market analytics/KPIs.
   - **Member 2:** Owns `market_data` PostgreSQL schema, ingestion API/script, and read APIs (`GET /api/market-data`).
   - **Member 1:** Owns read-only AI tool integration consuming Member 2's market API (and RAG indexing only if unstructured market documents are provided). Does **not** own scraper code.
4. **Explicit PRD Deviation (Requires Approval):** Storing structured competitor rates in PostgreSQL rather than auto-syncing all scraped data into the Vector DB deviates from PRD Pillar 1 & MVP Phase 2.

### Decision Matrix — ODP-002

| Field | Value |
|---|---|
| **Decision ID** | `ODP-002` |
| **Conflicting sources** | Original PRD (Pillar 1, MVP Phase 2) vs. Project Plan (Sec 5 Member 4, Sec 10) & `05_demo_market_data.csv` |
| **Existing requirements** | PRD: Live scraper auto-updates Vector DB. Project Plan: Member 4 owns optional scraper/dataset feeding Dashboard analytics; demo fallback allowed. |
| **Available options** | **Option A:** Full PRD — Live scraper auto-syncs all market data into Vector DB.<br>**Option B:** Dual-path — Structured market data in PostgreSQL (Member 2 DB/API + Member 4 scraper/data + Member 1 read-only AI tool); unstructured market docs in Vector DB/RAG if ingested; document PRD Vector DB deviation.<br>**Option C:** Dashboard-only market analytics (no AI integration). |
| **Advantages** | **B:** Eliminates numeric hallucination in Vector DB, preserves Member 4 scraper ownership, supports `is_live_data=false` demo fallback. |
| **Disadvantages** | **B:** Explicitly deviates from PRD Pillar 1 Vector DB auto-sync for structured rates. |
| **MVP impact** | Keeps Member 4 unblocked and decouples Dashboard analytics from scraper fragility. |
| **Technical dependencies** | Member 4 (scraper/dataset); Member 2 (`market_data` DB & read API); Member 3 (Dashboard + `is_live_data` badge); Member 1 (read-only AI market tool). |
| **Recommendation** | **Option B** (Dual-path architecture with explicit PRD deviation approval). |
| **User approval** | `PENDING` |

---

## ODP-003 – Agent Architecture (Retain Refined Hybrid Architecture)

### Evidence & Source Comparison
- **Original PRD (Pillar 3):** 4 agents (`Router / Intent`, `RAG Support`, `Financial Calculator`, `Escalation`).
- **Project Plan (Sec 4):** 6 agents (adds `Customer Feedback` and `Market Intelligence`).
- **FinPilot Reference (Sec 4, 9, 11):** 7 pipeline layers, untrusted-input prompt-injection defense, structured JSON output.

### Security, Provenance & Workflow Refinements
1. **Defense-in-Depth Prompt-Injection Detection:** Prompt-injection defense must **not** rely solely on an LLM Router. It must combine: (a) deterministic pre-screening/pattern checks, (b) strict system-vs-untrusted-user message separation, and (c) hard tool-parameter allowlists outside LLM control.
2. **External Tool Authorization:** All tool authorization (`tenant_id`, `customer_id`, read-only permissions) must be enforced in Python/Backend code **outside model instructions**. LLM-extracted entities may suggest a `transaction_id`, but Backend code must verify ownership before returning data.
3. **Typed Provenance Validation in Response Handler:** The terminal `Response Handler` node must validate provenance according to result type before emitting output:
   - *Policy claims:* Must map to retrieved RAG `doc_id` + `section_ref` + chunk snippet.
   - *Transaction facts:* Must map to authorized Backend `transaction_api` response (`transaction_id`, `status`, timestamp).
   - *Financial calculations:* Must map to deterministic Python calculator output + `formula_used` + `assumptions[]`.
   - *Market facts:* Must map to timestamped `market_data` record (`captured_at`, `source_url`, `is_live_data`).
4. **Workflow State Transitions & Failure Handling:**
   - *Normal path:* `RECEIVED` → `PRE_SCREENING` → `ROUTING` → `TOOL_EXECUTION` → `RESPONSE_VALIDATION` → `AWAITING_HUMAN_REVIEW`.
   - *Escalation path:* Risk/hardship/dispute/injection/missing-info triggers `ESCALATED` → `RESPONSE_VALIDATION` (packages summary, reason, missing info, `block_auto_reply=true`) → `AWAITING_HUMAN_REVIEW`.
   - *Failure handling:* If any tool times out, returns empty/conflicting data, or fails Response Handler provenance validation, the workflow must **never** fabricate an answer; it transitions to `VALIDATION_FAILED` / `ESCALATED`, sets `requires_human_review=true`, and surfaces the gap explicitly.
5. **Customer Feedback:** Remains a **Dashboard analytics capability** (Router emits sentiment/topic tags; Backend/Pandas aggregates trends), not a separate runtime LLM agent.

### Decision Matrix — ODP-003

| Field | Value |
|---|---|
| **Decision ID** | `ODP-003` |
| **Conflicting sources** | Original PRD (4 agents) vs. Project Plan (6 agents) vs. FinPilot Reference (7 layers) |
| **Existing requirements** | PRD: 4 named agents. Project Plan: 6 named agents. |
| **Available options** | **Option A:** Strict PRD 4-agent roster only.<br>**Option B:** Hybrid Orchestrated Architecture (Router & RAG LLM nodes; deterministic Calculator/Transaction/Market tools with external auth; rule-based Escalation; Response Handler typed provenance gate; Customer Feedback as Dashboard analytics).<br>**Option C:** 6 independent runtime LLM agents. |
| **Advantages** | **B:** Lower latency/cost, zero LLM math/lookup hallucination, externalized security boundaries, typed provenance enforcement. |
| **Disadvantages** | **B:** Reclassifies Project Plan's Feedback/Market/Calculator agents as tools/analytics. |
| **MVP impact** | Clearer state machine and enforceable JSON contracts across Members 1, 2, and 3. |
| **Technical dependencies** | Member 1 (orchestration graph, guardrails, tools, Response Handler); Member 2 (Transaction/Market APIs, DB persistence); Member 3 (Review UI & Dashboard). |
| **Recommendation** | **Option B** (Refined Hybrid Architecture). |
| **User approval** | `PENDING` |

---

## ODP-004 – Transaction Lookup (Retain Option B1, Pending Authorization)

### Evidence & Source Comparison
- **Original PRD:** Omits Transaction Lookup from Pillar 3 and MVP Roadmap.
- **Project Plan (Step 6) & FinPilot (Sec 4–5):** Read-only Backend retrieval of transaction data.
- **Test Data (`02_support_tickets_test.*` & `03_mock_transactions.csv`):** 5 of 12 tickets (`TCK-1001..1004, 1011`) reference `TX-9001..9004, TX-9011`.

### Security & Ownership Rules
1. `tenant_id` must come strictly from **trusted authenticated context** (never from customer message text).
2. `customer_id` on the transaction record must be verified against the **authenticated customer identity and tenant membership** (or authorized tenant support-staff scope).
3. Customer-provided message text (e.g., asking about another customer's ID or injecting instructions as in `TCK-1009` / `EVAL-06`) must **never** authorize access to another customer's transactions.

### Proposed Schema for Synthetic Contracts Dataset (`TCK-1004` — Documentation Only, NOT Created)
To test `TCK-1004` (*"عايز أعرف القسط الشهري كام وفاضل عليا كام قسط"*) and Policy Sec 2 without altering `03_mock_transactions.csv`, a future synthetic fixture (`07_mock_contracts_demo.csv`) is proposed with fields:
- `contract_id` (string, e.g., `CNT-4004`)
- `tenant_id` (string, e.g., `TEN-DEMO-01`)
- `customer_id` (string, e.g., `CUS-004`)
- `transaction_id_ref` (string, e.g., `TX-9004`)
- `principal_egp` (decimal)
- `monthly_installment_egp` (decimal)
- `total_installments` (integer)
- `paid_installments` (integer)
- `remaining_installments` (integer)
- `next_due_date` (ISO date)
- `contract_status` (string: `Active` | `Closed`)
- `is_synthetic` (boolean: `true`)

> ⚠️ **This dataset has NOT been created.** Creation requires explicit user authorization.

### Decision Matrix — ODP-004

| Field | Value |
|---|---|
| **Decision ID** | `ODP-004` |
| **Conflicting sources** | Original PRD (omits Transaction Lookup) vs. Project Plan (Step 6) + Test Data (`03_mock_transactions.csv`, `TCK-1001..1004, 1011`) |
| **Existing requirements** | Project Plan & Test Data require payment status verification (`Successful/Pending/Failed`) and contract inquiry handling (`TCK-1004`). |
| **Available options** | **Option A:** Exclude Transaction Lookup from MVP (strict PRD).<br>**Option B1:** Deterministic read-only Backend `Transaction Lookup` tool with trusted `tenant_id` + `customer_id` ownership verification + **authorize adding synthetic `contracts` dataset** for `TCK-1004`.<br>**Option B2:** `Transaction Lookup` tool only; route `TCK-1004` to `ask_for_details` / human review. |
| **Advantages** | **B1:** Enables full end-to-end testing of all 5 transaction-linked tickets including `TCK-1004` with strict auth rules. |
| **Disadvantages** | **B1:** Expands PRD MVP slightly and requires user authorization to create the synthetic `contracts` file. |
| **MVP impact** | Required for Project Plan Sec 8 demo scenario and half of `02_support_tickets_test`. |
| **Technical dependencies** | Member 2 (read-only `/api/transactions/{id}` + ownership/tenant verification); Member 1 (tool call); User authorization for synthetic `contracts` fixture. |
| **Recommendation** | **Option B1** (Pending user approval and explicit authorization to create synthetic `contracts` dataset). |
| **User approval** | `PENDING` |

---

## ODP-005 – Human-in-the-Loop (Updated Recommendation: Option B – Copilot Mode)

### Exact Verbatim Requirements from Source Documents
1. **Company Policy (`03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md`):**
   - **Section 5 (Line 30 — Mandatory Outbound Approval):**
     > *"لا يرسل النظام ردًا نهائيًا إلى العميل ولا ينفذ أي إجراء مالي تلقائيًا؛ الموظف يراجع ويوافق أولًا."*
   - **Section 4 (Lines 22–24 — Risk-Based Escalation):**
     > *"تُرفع الشكوى إلى موظف بشري إذا عبّر العميل عن غضب شديد أو تهديد أو ضائقة مالية."*  
     > *"تُرفع الحالة أيضًا إذا تعارضت البيانات، أو لم تتوفر معلومات كافية، أو لم يجد النظام سياسة واضحة تجيب عن السؤال."*  
     > *"يجب أن يتضمن التصعيد ملخص الحالة وسبب التصعيد والمعلومات التي ما زالت مطلوبة."*
2. **Project Plan (`FinTech_CX_Market_Intelligence_Project_Plan_AR.docx`):**
   - **Section 3, Step 9:** *"الموظف يراجع النتيجة أو يعدلها أو يصعّد الحالة عند الحاجة. لا يتم تنفيذ إجراءات مالية تلقائيًا في النسخة الأولى."*
   - **Section 4 (`Escalation / Review Agent`):** *"يحدد الحالات التي تحتاج تدخل موظف، مثل نقص المعلومات أو تعارضها أو وجود شكوى حساسة، ويجهز ملخصًا للمراجعة."*
   - **Section 8 (`سيناريو عرض مقترح`):** *"ثم يحلل الرسالة ويجهز ملخصًا وردًا مقترحًا مع المصادر. يراجع الموظف النتيجة..."*
3. **Original PRD (Pillar 3 & MVP Phase 3):** Mentions `Escalation Agent` (Sentiment Analysis Thresholds & Webhooks) and MVP Phase 3 *"chat widget testing"*.

### Two Distinct Mechanisms (Under Proposed Option B – Copilot Mode)
1. **Mandatory Approval Before Every Final Outbound Reply:** Per Policy Sec 5 and Project Plan Step 9/Sec 8, **zero** AI-generated replies are sent directly to customers and **zero** financial actions are executed automatically; staff must review, optionally edit, and approve every draft.
2. **Additional Risk-Based Escalation:** Per Policy Sec 4 and Project Plan Sec 4, sensitive or uncertain cases (extreme anger/threats, financial hardship, failed-payment disputes, prompt injection, conflicting/missing data) receive an explicit escalation flag, priority queue routing, and a structured escalation summary + missing-information list.

> **Policy Integrity Note:** Existing Policy Sec 5 is **not** weakened or reinterpreted. Any future move to auto-reply on low-risk FAQs (Option C) would require explicit user authorization to revise Policy Sec 5.

### Decision Matrix — ODP-005

| Field | Value |
|---|---|
| **Decision ID** | `ODP-005` |
| **Conflicting sources** | Original PRD (Chat widget testing + Escalation Webhooks) vs. Policy Sec 5 & Project Plan Step 9 / Sec 8 (Staff reviews every reply; no auto-send) |
| **Existing requirements** | Policy Sec 5 & Project Plan: Mandatory staff review before any final reply or financial action. Policy Sec 4 & PRD Pillar 3: Risk-based escalation for sensitive/uncertain cases. |
| **Available options** | **Option A:** Escalation-only auto-reply widget (conflicts with Policy Sec 5).<br>**Option B:** **Copilot Mode** — Mandatory human approval before every final outbound reply + additional risk-based escalation flagging & routing.<br>**Option C:** Risk-based hybrid (requires explicit policy relaxation for low-risk auto-replies). |
| **Advantages** | **B:** 100% compliant with supplied Policy Sec 5 and Project Plan; eliminates unreviewed hallucination risk. |
| **Disadvantages** | **B:** Higher staff review latency; defers autonomous chat-widget auto-reply (PRD Phase 3) unless policy changes. |
| **MVP impact** | Aligns Member 3's Review UI and Member 2's `ai_responses` approval workflow directly with Policy Sec 5. |
| **Technical dependencies** | Member 3 (Copilot Review UI: Approve / Edit / Escalate); Member 2 (`ai_responses` state machine & `audit_logs`); Member 1 (`requires_human_review=true` + escalation flags). |
| **Recommendation** | **Option B – Copilot Mode** (Mandatory approval on every outbound reply + additional risk-based escalation). |
| **User approval** | `PENDING` |

---

## ODP-006 – Financial Calculator (Retain Limited Simple Flat-Rate Scope)

### Evidence & Source Comparison
- **Explicitly Documented (`04_calculator_test_cases.csv`, `00_README_AR.md`, `EVAL-05`):**
  - `CALC-01`: `12000`, `0%`, `12 months` → `12000` (`monthly = 1000`).
  - `CALC-02`: `12000`, `12%`, `12 months` → `13440` (`12000 + 12000*0.12*(12/12)`).
  - `CALC-03`: `10000`, `10%`, `10 months` → `10833.33` (`10000 + 10000*0.10*(10/12)`).
  - `EVAL-05`: `6 * 1250 EGP = 7500 EGP`.
  - `00_README_AR.md`: Explicitly states simple flat-rate is illustrative only and requires formula agreement.
  - **Policy Sec 3:** Explicitly states no fixed early repayment fee exists.

### Explicit Calculation & Rounding Specification (Resolved `CALC-03` Example)
1. **Rate & Period Units:** `annual_rate_percent` is annual percentage (`rate / 100`); `months` is integer month count (`months / 12`).
2. **Rounding Behavior:** Python `decimal.Decimal` with `ROUND_HALF_UP` to **2 decimal places** (`0.01 EGP`).
3. **Resolved `CALC-03` Rounding Distinction:**
   - **Exact Total Amount:** `10,000 + 10,000 * 0.10 * (10 / 12) = 10,833.3333...` → **`10,833.33 EGP`**.
   - **Indicative Monthly Installment:** `10,833.33 / 10 = 1,083.333` → **`1,083.33 EGP`**.
   - **Sum of 10 Rounded Installments:** `10 × 1,083.33 = 10,833.30 EGP` (differs from `10,833.33 EGP` by `0.03 EGP`).
   - **Distinction:** Outputs must clearly label **exact total amount** vs. **indicative monthly installment** and must **never** claim that equal rounded installments always sum exactly to the total.
   - **Fully Reconciled Installment Schedule:** **NOT supported** in MVP; no final-installment remainder adjustment is implemented or specified without explicit user approval.
4. **Unsupported Calculation Types (Refused, Never Invented):** Early repayment penalties, reducing-balance/compound interest, daily accruals, and late fees return `UNSUPPORTED_OR_UNCONFIGURED_FORMULA` and route to human review.

### Decision Matrix — ODP-006

| Field | Value |
|---|---|
| **Decision ID** | `ODP-006` |
| **Conflicting sources** | Original PRD (installments, accruals, early repayment penalties) vs. `04_calculator_test_cases.csv` & `00_README_AR.md` vs. Policy Sec 3 |
| **Existing requirements** | PRD: Deterministic Python calculator. Test Data: Zero-interest, simple flat-rate, multiplication only. Policy: No fixed early repayment fee. |
| **Available options** | **Option A:** Limited Deterministic MVP — Simple flat-rate & multiplication with `Decimal` (`ROUND_HALF_UP`, 2 decimals), distinguishing exact total vs. indicative monthly amount; refuse accruals/penalties/reconciled schedules.<br>**Option B:** Full PRD Calculator (requires user-supplied formulas & new test cases before coding). |
| **Advantages** | **A:** Zero invented formulas, accurate rounding disclosure on `CALC-03`, passes all existing tests. |
| **Disadvantages** | **A:** Defers reconciled schedules, reducing-balance interest, and penalty formulas to Post-MVP. |
| **MVP impact** | Safe deterministic tool for Member 1 without financial compliance risk. |
| **Technical dependencies** | Member 1 (Python `Decimal` calculator tool); User approval of formula scope. |
| **Recommendation** | **Option A** (Limited deterministic simple flat-rate scope; no unapproved remainder adjustments or penalty formulas). |
| **User approval** | `PENDING` |
