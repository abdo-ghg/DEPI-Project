# Agent Inter-Operation Contracts — Gap Analysis

> **Phase:** 0.5 – Source Recovery & Architecture Readiness (Documentation Only)  
> **Date:** 2026-11-28  
> **Scope:** Analysis of data contracts, dependencies, and gaps across the 6 core workflows based on the PRD, Project Plan, FinPilot Reference, and Test Data.  
> **Note:** Schemas below represent **documented expectations and identified gaps**, NOT finalized/approved API contracts.

---

## Common Cross-Cutting Requirements (From PRD & FinPilot)

1. **Tenant Context (PRD Section 5):** Every request across all workflows must carry `tenant_id` for logical DB isolation and isolated Vector DB collection scoping. *(Gap: Omitted in Project Plan).*
2. **Untrusted Input Boundary (FinPilot Section 11 / `EVAL-06`):** `customer_message` must be treated as untrusted input; system instructions and tool permissions must be isolated from prompt injection.
3. **Traceability:** Every workflow step should propagate `request_id` / `ticket_id` for `Audit_Logs`.

---

## Workflow 1: Router → RAG (`RAG Support Agent`)

- **Purpose:** Answer policy, compliance, and procedure questions with paragraph-level citations.
- **Documented Basis:** PRD Pillar 2 & 3; Project Plan Step 6; `01_sample_company_policy`; `EVAL-01`, `EVAL-02`, `EVAL-07`.
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `ticket_id`, `query_text`, `language` (`ar` | `en`)
  - *Optional:* `transaction_context` (e.g., payment `status` like `Pending`/`Failed`), `top_k`, `include_market_context` (per PRD MVP Phase 2)
- **Expected Output Schema:**
  - *Required:* `answer_found` (boolean), `retrieved_chunks` (list of `{doc_id, doc_title, section_ref, page_or_chunk_id, text_snippet, score}`), `grounded_answer_points`
  - *Optional:* `missing_info_flag` (boolean — e.g., early repayment fee not in policy), `confidence_or_review_flags`
- **Error & Failure States:** No documents uploaded for `tenant_id`; empty retrieval / below similarity threshold; conflicting policy versions.
- **Tenant & Auth:** Must query **only** the Vector DB collection/namespace belonging to `tenant_id`.
- **Source & Evidence Requirements:** Mandatory exact section/paragraph citation (Policy Section 5, `EVAL-01`). If not found, must explicitly state info is unavailable.
- **Ownership & Dependencies:** **Member 1** (RAG + Agents) owns retrieval logic; depends on **Member 2** (document upload API & DB storage) and **Member 4** (if scraped market data is indexed into Vector DB per PRD).
- **Identified Gaps:**
  - ❌ No agreed JSON schema between Router and RAG Agent.
  - ❌ Unclear whether RAG queries only tenant policy docs or also scraped market context (PRD vs. Project Plan conflict).

---

## Workflow 2: Router → Financial Calculator (`Financial Calculator Agent`)

- **Purpose:** Execute deterministic Python calculations for installments, totals, interest, and penalties.
- **Documented Basis:** PRD Pillar 3 & MVP Phase 1; Project Plan Section 4; `04_calculator_test_cases.csv`; `TCK-1005`; `EVAL-05`.
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `ticket_id`, `calculation_type` (e.g., `installment_total`, `simple_interest_plan`, `early_repayment`), `numeric_inputs` (`principal_egp`, `annual_rate_percent`, `months`, or `installment_amount`, `count`)
  - *Optional:* `contract_id`, `currency` (default `EGP`)
- **Expected Output Schema:**
  - *Required:* `calculation_success` (boolean), `result_value`, `currency`, `formula_used`, `assumptions` (list — per `EVAL-05` & Policy Section 2)
  - *Optional:* `monthly_installment`, `total_interest`, `breakdown`
- **Error & Failure States:** Missing/ambiguous numeric inputs (must not guess); invalid/negative numbers; unsupported `calculation_type` (e.g., early repayment penalty when no formula is defined).
- **Tenant & Auth:** Must apply tenant-specific pricing/interest formula rules once configured per `tenant_id`.
- **Source & Evidence Requirements:** Must return exact deterministic formula and input values used (no LLM math).
- **Ownership & Dependencies:** **Member 1** owns deterministic Python tool; depends on **product/business approval** of formulas.
- **Identified Gaps:**
  - ❌ Formula ambiguity: `04_calculator_test_cases.csv` uses simple flat interest, while PRD mentions interest accruals & early repayment penalties without formulas.
  - ❌ Entity extraction contract (how Router extracts numbers from free text like `TCK-1005` into structured tool arguments) is undefined.

---

## Workflow 3: Router → Transaction Lookup (`Business Data Retrieval`)

- **Purpose:** Verify payment status (`Pending`, `Successful`, `Failed`), amounts, and installment counts from operational records.
- **Documented Basis:** Project Plan Step 6; FinPilot Sections 4–5; `02_support_tickets_test.csv`; `03_mock_transactions.csv`. *(Note: Not listed as an agent in PRD Pillar 3).*
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `ticket_id`, `transaction_id` (e.g., `TX-9001`) OR `customer_id`
  - *Optional:* `date_range`, `lookup_type` (`payment_status` | `contract_schedule`)
- **Expected Output Schema:**
  - *Required:* `record_found` (boolean), `transaction_id`, `status` (`Successful` | `Pending` | `Failed`), `amount_egp`, `transaction_date`
  - *Optional:* `customer_id`, `installment_number`, `total_installments`, `contract_details`
- **Error & Failure States:** `transaction_id` missing from customer message (`TCK-1004` / `TCK-1012`); `record_found=false`; backend API timeout; cross-tenant ID mismatch.
- **Tenant & Auth:** Strict **read-only** access scoped by `tenant_id` and `customer_id` (FinPilot Section 11). Must never return another customer's or tenant's record (`TCK-1009`, `EVAL-06`).
- **Source & Evidence Requirements:** Must tag returned facts as `source: "transaction_api"` with `transaction_id` and timestamp, distinct from RAG policy text.
- **Ownership & Dependencies:** **Member 2** (Database + Backend API) provides read-only endpoint; **Member 1** consumes it in agent workflow.
- **Identified Gaps:**
  - 🔴 **PRD Omission:** PRD Pillar 3 does not include a Transaction Lookup component or Business API integration.
  - ❌ **Missing Contract/Schedule Data:** `TCK-1004` asks for monthly installment & remaining count, and Policy Section 2 requires contract data, but `03_mock_transactions.csv` only has single payment rows (no contract schedule table).

---

## Workflow 4: Router → Market Intelligence (`Market Intelligence Agent`)

- **Purpose:** Analyze competitor rates, central bank announcements, FX rates, and market trends.
- **Documented Basis:** PRD Pillar 1 & 4; Project Plan Section 4 & Member 4; `05_demo_market_data.csv`.
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `query_or_analysis_type` (`competitor_comparison` | `rate_alert` | `market_summary`)
  - *Optional:* `product_type` (e.g., `Installment Plan 6M`), `competitor_names`, `date_range`
- **Expected Output Schema:**
  - *Required:* `data_records` (`source_name`, `product`, `rate_percent`, `fee_egp`, `captured_at`, `source_url`), `is_live_data` (boolean), `summary`
  - *Optional:* `comparison_metrics`, `alerts`
- **Error & Failure States:** Scraper blocked/failed; stale market data; empty competitor match.
- **Tenant & Auth:** Global/shared market data vs. tenant-specific competitor watchlists (undefined in PRD).
- **Source & Evidence Requirements:** Must include `source_url`, `captured_at`, and explicit `is_live_data` flag (`00_README_AR.md`, Project Plan Section 10).
- **Ownership & Dependencies:** **Member 4** (Market Data + Scraper + Analytics) prepares data/analytics; **Member 2** exposes via DB/API; **Member 1** connects to Agent (if queried conversationally).
- **Identified Gaps:**
  - 🔴 **Scope Conflict:** PRD puts scraped data into Vector DB for query context; Project Plan treats Market Intelligence primarily as a Dashboard analytics feed by Member 4, not a live customer-support Router path.
  - ❌ No test tickets in `02_support_tickets_test.csv` or `06_model_evaluation_tests.json` test Market Intelligence queries via the Router.

---

## Workflow 5: Router → Human Escalation (`Escalation / Review Agent`)

- **Purpose:** Detect angry/high-risk/hardship/disputed/ambiguous/unsafe cases and hand off structured context to human staff.
- **Documented Basis:** PRD Pillar 3 (`Sentiment Analysis Thresholds & Webhooks`); Project Plan Section 4; FinPilot Section 12; Policy Section 4; `TCK-1003`, `TCK-1006`, `TCK-1009`, `TCK-1012`.
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `ticket_id`, `customer_message`, `escalation_reason` (e.g., `financial_hardship`, `failed_payment_dispute`, `very_negative_sentiment`, `prompt_injection`, `missing_policy_or_data`), `sentiment`, `priority`
  - *Optional:* `partial_evidence` (retrieved policy/transaction facts so far), `missing_information_list`
- **Expected Output Schema:**
  - *Required:* `escalated` (boolean), `escalation_queue_or_team`, `case_summary`, `escalation_reason`, `required_missing_info` (per Policy Section 4), `block_auto_reply` (boolean)
  - *Optional:* `webhook_delivery_status` (per PRD Pillar 3)
- **Error & Failure States:** Webhook delivery failure (PRD); missing escalation reason; failure to block unsafe/prompt-injection reply.
- **Tenant & Auth:** Escalation must route only to authorized staff within the same `tenant_id`; logged in `Audit_Logs`.
- **Source & Evidence Requirements:** Policy Section 4 requires escalation payload to include: (1) case summary, (2) escalation reason, (3) information still required.
- **Ownership & Dependencies:** **Member 1** (trigger logic & summary); **Member 2** (persistence, audit log, webhook/queue); **Member 3** (human review UI).
- **Identified Gaps:**
  - ❌ Delivery mechanism undefined: PRD specifies **Webhooks**; Project Plan & FinPilot specify **Agent Review Queue / Dashboard**.

---

## Workflow 6: Tool/Agent → Response Handler (`AI Reasoning & Validation`)

- **Purpose:** Synthesize verified facts from tools (RAG, Calculator, Transaction, Market) into a structured output and draft reply with guardrails.
- **Documented Basis:** FinPilot Sections 4, 9, 11, 12; Project Plan Steps 8–9; Policy Section 5; `06_model_evaluation_tests.json`.
- **Expected Input Schema:**
  - *Required:* `tenant_id`, `ticket_id`, `language`, `intent_category`, `tool_outputs` (tagged by source type: `rag` | `transaction_api` | `calculator` | `market_data`), `escalation_flags`
  - *Optional:* `conversation_history`
- **Expected Output Schema (aligned with FinPilot Section 9):**
  - *Required:* `ticket_category`, `priority`, `case_summary`, `verified_facts` (each with `source`), `policy_references`, `recommended_next_step`, `draft_reply` (in customer's language), `requires_human_review` (boolean), `confidence_or_review_flags`
  - *Optional:* `is_live_data_disclaimer` (if market data used)
- **Error & Failure States:** Hallucinated citation (citation not in `retrieved_chunks`); language mismatch; missing source for a factual claim; attempting to confirm `Pending` payment or invent fees.
- **Tenant & Auth:** Response must never leak cross-tenant or other-customer PII; human approval required before external send (Project Plan/FinPilot) or strict guardrail check before widget display (PRD).
- **Source & Evidence Requirements:** Every policy/transaction/calculation claim must map to a verified tool output in the same request.
- **Ownership & Dependencies:** **Member 1** produces structured JSON; **Member 2** validates/stores `AI_Responses` and `Retrieved_Sources`; **Member 3** renders draft + evidence for human review.
- **Identified Gaps:**
  - ❌ **Output JSON Schema not formally signed off** between Member 1 (AI), Member 2 (Backend), and Member 3 (Frontend).
  - ❌ **HITL Mode Conflict:** Whether `requires_human_review` is always `true` (Copilot MVP) or conditional (Chat Widget with Escalation) is unresolved.
