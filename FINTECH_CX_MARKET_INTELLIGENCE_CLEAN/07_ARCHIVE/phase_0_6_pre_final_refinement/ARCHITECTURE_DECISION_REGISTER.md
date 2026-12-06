# Architecture Decision Register (Refined — ODP-001 to ODP-006)

> **Status:** `PHASE 0.6 – REFINED DECISION PACKAGE – PENDING USER APPROVAL`  
> **Date:** 2026-11-28  
> **Rule:** Recommendations are proposals only. **All decisions remain `PENDING` until explicit user approval.**

---

## ODP-001 – Multi-Tenancy (Refined Option B)

### Evidence & Source Comparison
- **Original PRD (Sec 1, Pillar 2, Pillar 4, Sec 5, MVP Phase 3):** Defines product as *"Vertical B2B SaaS (Multi-Tenant)"*, mandating logical `TenantID` separation across relational DBs, isolated Vector DB collections, AES-256 at rest, TLS 1.3 in transit, zero model training, API key management, and widget integration scripts.
- **Project Plan:** Omits `TenantID`, API key management, and widget scripts entirely.
- **FinPilot Reference (Sec 8 & 11):** Models `Organizations` and `Multi-Tenant Isolation` with RBAC and `Audit_Logs`.

### Mandatory Day-1 Isolation Scope (Under Retained Option B)
If Option B is approved, `tenant_id` isolation is **mandatory from Day 1** across all 4 layers:
1. **PostgreSQL:** Every tenant-scoped table (`documents`, `tickets`, `ticket_analysis`, `ai_responses`, `transactions`, `audit_logs`) must include a non-null `tenant_id` foreign key and query-level filtering.
2. **Vector DB:** Isolated collection/namespace per `tenant_id` (ChromaDB/Qdrant) or mandatory `tenant_id` metadata filter enforced in the retrieval wrapper (`pgvector`/FAISS). Cross-tenant retrieval must be impossible at the query layer.
3. **Backend APIs:** Auth/request middleware must resolve `tenant_id` from authenticated user/session context (never trusting client-supplied `tenant_id` without authorization check).
4. **AI Service Authorization:** Every call to the AI orchestration service (`/ai/tickets/analyze`, `/ai/rag/index`) and every internal tool call (RAG, Transaction Lookup, Calculator) must propagate and validate `tenant_id`.

### Trade-Offs
- **Deferred (Post-MVP):** Self-service API key rotation UI and external embeddable JS chat widget scripts (PRD Pillar 4).
- **Security Implication:** Deferring self-service widget/API-key UIs does **not** weaken data isolation as long as all 4 layers above enforce `tenant_id` from Day 1.

### Decision Matrix — ODP-001

| Field | Value |
|---|---|
| **Decision ID** | `ODP-001` |
| **Conflicting sources** | Original PRD (Sec 1, Pillar 2, Pillar 4, Sec 5, MVP Phase 3) vs. Project Plan (omits multi-tenancy) |
| **Existing requirements** | PRD: Mandatory `TenantID` relational & Vector DB isolation, API key mgmt, widget scripts. Project Plan: Single-workspace demo. |
| **Available options** | **Option A:** Full PRD Multi-Tenancy (DB + Vector + API keys + Widget UI).<br>**Option B:** Mandatory Day-1 `tenant_id` isolation across PostgreSQL, Vector DB, Backend APIs, and AI Service Auth; defer self-service API key UI & external JS widget scripts.<br>**Option C:** Single-tenant MVP only. |
| **Advantages** | **B:** Prevents cross-tenant data leaks and costly DB/Vector rewrites while fitting the 16-day timeline. |
| **Disadvantages** | **B:** Defers PRD Pillar 4 API key & external widget UI to Post-MVP. |
| **MVP impact** | Low engineering overhead (schema + middleware scoping) with high SaaS readiness. |
| **Technical dependencies** | Member 2 (PostgreSQL `tenant_id` schema & auth middleware); Member 1 (Vector DB & AI service `tenant_id` enforcement); Member 3 (tenant-scoped login/context). |
| **Recommendation** | **Retain Option B** (with mandatory 4-layer Day-1 `tenant_id` isolation). |
| **User approval** | `PENDING` |

---

## ODP-002 – Market Intelligence Architecture (Refined Option B)

### Evidence & Source Comparison
- **Original PRD (Pillar 1 & MVP Phase 2):** Live Web Scraper (`BeautifulSoup, Playwright, Scrapy`) monitors central bank interest rate announcements, FX rates, and competitor pricing structures, and *"Automatically updates the dynamic knowledge context in the Vector DB for real-time awareness."*
- **Project Plan (Sec 5 & Sec 10):** Assigns Market Data + limited Scraper + Analytics to **Member 4**; explicitly allows skipping Live Web Scraper in favor of pre-collected/demo datasets (`05_demo_market_data.csv`, `is_live_data=false`) for the Dashboard.

### Explicit PRD Deviation & Dual Storage/Retrieval Paths
Retaining Option B **explicitly deviates** from PRD Pillar 1's requirement that all scraped market data auto-syncs into the Vector DB:
- **Path 1 — Structured Market Data (Competitor Pricing, Rates, Fees):**
  - *Examples:* `05_demo_market_data.csv` (`source_name, product, rate_percent, fee_egp, captured_at, source_url, is_live_data`).
  - *Storage:* **PostgreSQL** (`market_data` table) owned by Member 2/4.
  - *Retrieval:* Direct SQL/REST queries for **Interactive Dashboard** charts/tables (Member 3) + optional read-only structured tool for AI-agent comparison queries (preventing numeric hallucination in Vector DB).
- **Path 2 — Unstructured Market Documents (Central Bank Announcements, Policy Briefs):**
  - *Storage:* **Vector DB (RAG)** with metadata (`source_url`, `captured_at`, `is_live_data`, `doc_type="market_doc"`).
  - *Retrieval:* Hybrid RAG retrieval with explicit timestamp & `is_live_data` attribution. *(Optional in MVP if only structured competitor CSV is used).*
- **Freshness & Stale-Data Handling:** Every record/chunk must store `captured_at`, `source_url`, and `is_live_data`. Demo data (`is_live_data=false`) must carry a visible disclaimer in both Dashboard and AI outputs.

### Decision Matrix — ODP-002

| Field | Value |
|---|---|
| **Decision ID** | `ODP-002` |
| **Conflicting sources** | Original PRD (Pillar 1, MVP Phase 2) vs. Project Plan (Sec 5 Member 4, Sec 10) & `05_demo_market_data.csv` |
| **Existing requirements** | PRD: Live scraper auto-updates Vector DB. Project Plan: Member 4 owns optional scraper/dataset feeding Dashboard analytics; demo fallback allowed. |
| **Available options** | **Option A:** Full PRD — Live scraper auto-syncs all market data into Vector DB.<br>**Option B:** Dual-path — Structured market rates in PostgreSQL (Dashboard + optional read-only AI tool); unstructured market docs in Vector DB if ingested; Member 4 owns ingestion/scraper; document PRD Vector DB deviation.<br>**Option C:** Dashboard-only market analytics (no AI integration). |
| **Advantages** | **B:** Eliminates numeric hallucination in Vector DB, preserves Member 4 ownership, supports demo fallback (`is_live_data=false`). |
| **Disadvantages** | **B:** Deviates from PRD Pillar 1 Vector DB auto-sync for structured rates (requires explicit approval). |
| **MVP impact** | Keeps Member 4 unblocked and prevents scraper fragility from delaying the Dec 13 demo. |
| **Technical dependencies** | Member 4 (dataset/scraper); Member 2 (`market_data` table & read API); Member 3 (Dashboard + `is_live_data` badge); Member 1 (optional read-only market tool). |
| **Recommendation** | **Retain Option B** (with explicit PRD deviation documented). |
| **User approval** | `PENDING` |

---

## ODP-003 – Final Agent Roster (Refined Hybrid Architecture)

### Evidence & Source Comparison
- **Original PRD (Pillar 3):** 4 agents (`Router / Intent Agent`, `RAG Support Agent`, `Financial Calculator Agent`, `Escalation Agent`).
- **Project Plan (Sec 4):** 6 agents (adds `Customer Feedback Agent` and `Market Intelligence Agent`).
- **FinPilot Reference (Sec 4 & 9):** 7 pipeline layers + structured JSON response output.

### Refined Hybrid Classification
- **LLM-Driven Nodes:**
  1. `Router / Intent Node`: Language detection (`ar`/`en`), intent classification, sentiment/risk scoring, entity extraction, and prompt-injection guardrails.
  2. `RAG Support Node`: Hybrid retrieval (BM25 + dense) scoped by `tenant_id` with paragraph/section citations.
- **Deterministic / API Tools (NOT LLM Agents):**
  3. `Financial Calculator Tool`: Deterministic Python `Decimal` execution.
  4. `Transaction Lookup Tool`: Read-only Backend API query (ODP-004).
  5. `Market Data Read Tool`: Read-only SQL/API query for structured market snapshots (ODP-002).
- **Workflow / Validation Nodes:**
  6. `Human Escalation Node`: Rule-based + sentiment/risk threshold trigger packaging case summary, reason, and missing info.
  7. `Response Handler Node` *(Terminal Pre-Output Node)*: Sits **after** all tool/agent/escalation branches and **before** returning to Backend/UI. Responsible for: (a) synthesizing verified tool outputs, (b) validating that every policy/transaction/math claim maps to an actual retrieved source (no hallucinated citations), (c) formatting the strict JSON output schema, and (d) setting `requires_human_review` / blocking unsafe replies.
- **Dashboard Analytics Capability (NOT a Runtime LLM Agent):**
  8. `Customer Feedback`: Per-ticket sentiment and topic tags are emitted by the `Router / Intent Node` and persisted by Backend; trend charts and complaint clustering are **Dashboard SQL/Pandas analytics** (not a separate runtime LLM agent).

### Decision Matrix — ODP-003

| Field | Value |
|---|---|
| **Decision ID** | `ODP-003` |
| **Conflicting sources** | Original PRD (4 agents) vs. Project Plan (6 agents) vs. FinPilot Reference (7 layers) |
| **Existing requirements** | PRD: 4 named agents. Project Plan: 6 named agents. |
| **Available options** | **Option A:** Strict PRD 4-agent roster only.<br>**Option B:** Hybrid Orchestrated Architecture (Router & RAG as LLM nodes; Calculator/Transaction/Market as deterministic/API tools; Escalation & Response Handler as workflow/validation nodes; Customer Feedback as Dashboard analytics).<br>**Option C:** 6 independent LLM agents. |
| **Advantages** | **B:** Lower latency/cost, zero LLM math/lookup hallucination, clear Response Handler validation gate, covers all Project Plan capabilities. |
| **Disadvantages** | **B:** Reclassifies Project Plan's "Feedback/Market/Calculator Agents" as tools/analytics rather than standalone LLM agents. |
| **MVP impact** | Simplifies Member 1's LangGraph/LangChain implementation and unifies Backend/Frontend output contracts. |
| **Technical dependencies** | Member 1 (orchestration graph, tools, Response Handler); Member 2 (Transaction/Market APIs, DB persistence); Member 3 (Dashboard feedback charts). |
| **Recommendation** | **Retain Option B** (Hybrid Architecture with Response Handler validation gate and Dashboard-based Customer Feedback). |
| **User approval** | `PENDING` |

---

## ODP-004 – Transaction Lookup (Refined)

### Evidence & Source Comparison
- **Original PRD:** Omits Transaction Lookup from Pillar 3 and MVP Roadmap.
- **Project Plan (Step 6) & FinPilot (Sec 4–5):** Backend retrieves transaction data (`Business Data Retrieval`, read-only).
- **Test Data (`02_support_tickets_test.*` & `03_mock_transactions.csv`):** 5 of 12 tickets (`TCK-1001, 1002, 1003, 1004, 1011`) reference `TX-9001..9004, TX-9011`.
- **`TCK-1004` Gap Analysis:** `TCK-1004` asks *"عايز أعرف القسط الشهري كام وفاضل عليا كام قسط"* (`required_action: retrieve_contract_data_or_ask_for_details`). `03_mock_transactions.csv` only contains single-payment rows (`amount_egp, status, transaction_date, installment_number, total_installments`), not a contract/installment schedule entity.
  - *Evaluation of adding synthetic contracts dataset:* Adding a clearly labeled synthetic `contracts` test dataset (e.g., `contract_id, customer_id, tenant_id, monthly_installment_egp, total_installments, paid_installments, remaining_installments, next_due_date`) would allow full end-to-end testing of `TCK-1004` and Policy Sec 2 (*"يجب الرجوع إلى بيانات العقد أو جدول الأقساط"*). Otherwise, `TCK-1004` must fall back to `ask_for_details` / human review. *(Not created yet — requires explicit user authorization).*

### Decision Matrix — ODP-004

| Field | Value |
|---|---|
| **Decision ID** | `ODP-004` |
| **Conflicting sources** | Original PRD (omits Transaction Lookup) vs. Project Plan (Step 6) + Test Data (`03_mock_transactions.csv`, `TCK-1001..1004, 1011`) |
| **Existing requirements** | Project Plan & Test Data require payment status verification (`Successful/Pending/Failed`) and contract inquiry handling (`TCK-1004`). |
| **Available options** | **Option A:** Exclude Transaction Lookup from MVP (strict PRD).<br>**Option B1:** Include deterministic read-only Backend `Transaction Lookup` tool (seeded from `03_mock_transactions.csv` with `tenant_id` + `customer_id` auth check) + **add clearly labeled synthetic `contracts` dataset** for `TCK-1004`.<br>**Option B2:** Include `Transaction Lookup` tool only; route `TCK-1004` to `ask_for_details` / human review. |
| **Advantages** | **B1:** Enables full automated testing of all 5 transaction-linked tickets including `TCK-1004`. **B2:** Zero new test data needed. |
| **Disadvantages** | **B1:** Requires user authorization to create a new synthetic fixture. **B2:** Leaves contract schedule lookup untested. |
| **MVP impact** | Deterministic Backend tool is essential for the Project Plan Sec 8 demo scenario. |
| **Technical dependencies** | Member 2 (read-only `/api/transactions/{id}` + `tenant_id`/`customer_id` check); Member 1 (tool integration); User authorization if synthetic `contracts` file is added. |
| **Recommendation** | **Retain Deterministic Backend Transaction Lookup Tool** (recommend **Option B1** pending user authorization for synthetic `contracts` fixture). |
| **User approval** | `PENDING` |

---

## ODP-005 – Human-in-the-Loop (Open — NOT Finalized)

### Exact Verbatim Requirements from Source Documents

1. **Company Policy (`03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md`):**
   - **Section 5 (Line 30 — Mandatory Human Approval):**
     > *"لا يرسل النظام ردًا نهائيًا إلى العميل ولا ينفذ أي إجراء مالي تلقائيًا؛ الموظف يراجع ويوافق أولًا."*  
     *(The system does not send a final reply to the customer and does not execute any financial action automatically; the employee reviews and approves first.)*
   - **Section 4 (Lines 22–24 — Risk-Based Escalation):**
     > *"تُرفع الشكوى إلى موظف بشري إذا عبّر العميل عن غضب شديد أو تهديد أو ضائقة مالية."*  
     > *"تُرفع الحالة أيضًا إذا تعارضت البيانات، أو لم تتوفر معلومات كافية، أو لم يجد النظام سياسة واضحة تجيب عن السؤال."*  
     > *"يجب أن يتضمن التصعيد ملخص الحالة وسبب التصعيد والمعلومات التي ما زالت مطلوبة."*

2. **Project Plan (`05_PROJECT_PLAN_AND_TEAM/FinTech_CX_Market_Intelligence_Project_Plan_AR.docx`):**
   - **Section 3, Step 9 (`9) المراجعة البشرية`):**
     > *"الموظف يراجع النتيجة أو يعدلها أو يصعّد الحالة عند الحاجة. لا يتم تنفيذ إجراءات مالية تلقائيًا في النسخة الأولى."*
   - **Section 4 (`Escalation / Review Agent`):**
     > *"يحدد الحالات التي تحتاج تدخل موظف، مثل نقص المعلومات أو تعارضها أو وجود شكوى حساسة، ويجهز ملخصًا للمراجعة."*
   - **Section 8 (`8. سيناريو عرض مقترح`):**
     > *"ثم يحلل الرسالة ويجهز ملخصًا وردًا مقترحًا مع المصادر. يراجع الموظف النتيجة، وبعدها تظهر بيانات الحالة وتحليلات الشكاوى على الـDashboard."*

3. **Original PRD (Pillar 3 & MVP Phase 3):**
   - Mentions `Escalation Agent` (*"Identifies unsatisfied/angry users and hands off context to human staff"* via *Sentiment Analysis Thresholds & Webhooks*) and MVP Phase 3 *"chat widget testing"*.

### Distinction: Mandatory Human Approval vs. Risk-Based Escalation
- **Mandatory Human Approval (Copilot Gate):** Governs **outbound delivery** — *every* AI-generated draft reply must be reviewed/approved by a human agent before reaching the customer (explicitly stated in Policy Sec 5 and demonstrated in Project Plan Sec 3 Step 9 & Sec 8).
- **Risk-Based Escalation (Triage & Routing Gate):** Governs **priority & ownership** — high-risk cases (angry/threat, financial hardship, failed-payment dispute, prompt injection, conflicting/missing data) are automatically flagged, blocked from routine handling, and routed to a specialized human queue/webhook with a structured summary + missing info list (Policy Sec 4 & Project Plan Sec 4).

> **Note:** Per Phase 0.6 refinement instructions, **Copilot Mode is NOT finalized here**. Both options remain open for user decision.

### Decision Matrix — ODP-005

| Field | Value |
|---|---|
| **Decision ID** | `ODP-005` |
| **Conflicting sources** | Original PRD (Chat widget testing + Escalation Webhooks) vs. Policy Sec 5 & Project Plan Step 9 / Sec 8 (Staff reviews every result; no auto-send) |
| **Existing requirements** | Policy Sec 5: No final reply sent & no financial action executed without staff review/approval. Policy Sec 4 & PRD Pillar 3: Escalate high-risk/angry/hardship/missing-info cases. |
| **Available options** | **Option A:** Escalation-only (widget auto-replies on normal queries; escalates only on risk/sentiment triggers — conflicts with Policy Sec 5).<br>**Option B:** Copilot Mode (mandatory human approval on every draft reply + risk-based escalation flagging for priority routing).<br>**Option C:** Risk-based hybrid (human approval required for payments/hardship/calculations/escalations/low-confidence; configurable auto-reply only for verified low-risk policy FAQs if Policy Sec 5 is relaxed). |
| **Advantages** | **A:** Lowest latency. **B:** Maximum safety & 100% Policy Sec 5 compliance. **C:** Balances latency and safety if policy allows. |
| **Disadvantages** | **A:** High compliance/hallucination risk; violates Policy Sec 5. **B:** Higher human review workload & latency. **C:** Risk of misrouted edge cases; requires Policy Sec 5 revision. |
| **MVP impact** | Determines Member 3's Review UI workflow and Member 2's response state machine. |
| **Technical dependencies** | Member 3 (Review/Widget UI); Member 2 (`ai_responses` approval states, `audit_logs`, optional webhooks); Member 1 (`requires_human_review` & escalation flags). |
| **Recommendation** | **Open / Not Finalized** — User must decide between **Option B** (strict Policy Sec 5 Copilot) and **Option C** (Risk-Based Hybrid) vs. **Option A** (PRD Widget + Escalation). |
| **User approval** | `PENDING` |

---

## ODP-006 – Financial Calculator (Refined Limited Deterministic Scope)

### Evidence & Source Comparison
- **Explicitly Documented in Source Files (`04_calculator_test_cases.csv` & `00_README_AR.md` & `EVAL-05`):**
  - `CALC-01`: `principal=12000`, `rate=0`, `months=12` → `expected_simple_total_egp=12000` (`monthly installment = 1000`).
  - `CALC-02`: `principal=12000`, `rate=12`, `months=12` → `expected_simple_total_egp=13440` (`12000 + 12000*0.12*(12/12)`).
  - `CALC-03`: `principal=10000`, `rate=10`, `months=10` → `expected_simple_total_egp=10833.33` (`10000 + 10000*0.10*(10/12)`).
  - `EVAL-05` (`TCK-1005`): `6 * 1250 EGP = 7500 EGP`.
  - `00_README_AR.md`: Explicitly warns simple flat interest is illustrative only and *"يجب الاتفاق على معادلة الحساب المعتمدة قبل اعتماد نتائجها في المنتج"*.
  - **Policy Sec 3:** *"لا توجد في هذا الدليل نسبة أو رسوم ثابتة للسداد المبكر."*
- **Original PRD (Sec 2 & Pillar 3):** Mentions installment schedules, interest accruals, and early repayment penalties, but provides **no** mathematical formulas.

### Explicit Calculation Specification (Under Limited MVP Scope)
1. **Rate Units:** `annual_rate_percent` is expressed as an annual percentage (e.g., `12.0` means `12%` per year, converted via `Decimal(annual_rate_percent) / Decimal('100')`).
2. **Period Units:** `months` is an integer count of months (converted to annual fraction via `Decimal(months) / Decimal('12')`).
3. **Rounding Behavior:** Exact arithmetic using Python `decimal.Decimal`, rounded to **2 decimal places** (`Decimal('0.01')`) using `ROUND_HALF_UP` (matches `10833.33` in `CALC-03`).
4. **Installment Allocation:** For simple total / equal-installment queries (`CALC-01` / `TCK-1005`), `monthly_installment = (total / months)` rounded to 2 decimal places (`0.01 EGP`). Any remainder-cent allocation rule (e.g., adjusting the final installment so the sum equals `total` exactly) must be explicitly approved if full amortization schedules are added later.
5. **Unsupported Calculation Types (Explicitly Refused, Never Invented):**
   - Early repayment penalties (blocked by Policy Sec 3 — no fee/formula defined).
   - Reducing-balance / compound interest / APR amortization schedules.
   - Daily interest accruals or late-payment penalties.
   - *Behavior:* Return `calculation_success: false`, `error_code: "UNSUPPORTED_OR_UNCONFIGURED_FORMULA"`, and escalate/request human review.

### Decision Matrix — ODP-006

| Field | Value |
|---|---|
| **Decision ID** | `ODP-006` |
| **Conflicting sources** | Original PRD (installments, accruals, early repayment penalties) vs. `04_calculator_test_cases.csv` & `00_README_AR.md` (illustrative simple flat-rate only) vs. Policy Sec 3 |
| **Existing requirements** | PRD: Deterministic Python calculator. Test Data: Zero-interest, simple flat-rate, and multiplication only; warns formula needs approval. Policy: No fixed early repayment fee. |
| **Available options** | **Option A:** Limited Deterministic MVP — Support installment multiplication + simple flat-rate (`P + P*(r/100)*(m/12)`) using Python `Decimal` (`ROUND_HALF_UP` to 2 decimals); explicitly refuse/escalate accruals, reducing-balance, and early repayment penalties.<br>**Option B:** Full PRD Calculator (requires user to supply exact business formulas & new test cases for accruals, reducing-balance, and early repayment penalties before coding). |
| **Advantages** | **A:** Zero invented financial formulas, passes `CALC-01..03` & `EVAL-05`, respects Policy Sec 3. |
| **Disadvantages** | **A:** Defers reducing-balance, accruals, and penalty math to Post-MVP. |
| **MVP impact** | Unblocks Member 1's deterministic Python tool safely without compliance risk. |
| **Technical dependencies** | Member 1 (Python `Decimal` calculator tool); User approval of formula limits. |
| **Recommendation** | **Retain Option A** (limited deterministic simple flat-rate & multiplication scope; no unapproved formulas). |
| **User approval** | `PENDING` |
