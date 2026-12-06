# MVP Scope Options (Final Pre-Approval Review)

> **Status:** `PHASE 0.6 – FINAL REVIEW PACKAGE – PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29  
> **Timeline Context:** Project Plan targets a 16-day delivery window (28 Nov – 13 Dec 2026, feature freeze 11 Dec).  
> **Previous Version Preserved At:** `07_ARCHIVE/phase_0_6_pre_final_refinement/MVP_SCOPE_OPTIONS.md`

### Revision History
| Version | Date | Summary |
|---|---|---|
| v1.0 | 2026-11-28 | Initial 3 MVP scope options |
| v1.1 | 2026-11-29 | Removed unsupported 16-day certainty; added must-have capabilities, dependencies, deferred items, schedule risks, and minimum acceptance criteria |
| v1.2 | 2026-11-29 | Resolved G1: added measurable acceptance criteria for CALC-03 rounding disclosure, Response Handler typed provenance, and Customer Feedback Dashboard aggregation |

---

## Option 1: Strict Full-PRD Baseline
- **Includes:** Full Multi-Tenancy (`TenantID` + API Key Mgmt + Embeddable Chat Widget Scripts), Live Web Scraper auto-syncing into Vector DB, Hybrid RAG, Deterministic Calculator (including accruals & early repayment penalties), Escalation Webhooks.
- **Assessment:** Very high schedule risk for 16 days; lacks approved formulas for accruals/penalties and omits Transaction Lookup needed by `TCK-1001..1004, 1011`.

---

## Option 2: Recommended Reconciled MVP Baseline (Proposed — `PENDING`)

> ⚠️ **Schedule Realism Notice:** Retaining Option 2 is **NOT guaranteed** to complete within 16 days without disciplined scope freeze and early API contract sign-off. Mandatory security (`tenant_id` isolation, untrusted-input guardrails) and grounding/HITL requirements **must NOT be silently weakened** to meet the calendar date.

### 1. Must-Have Demo Capabilities
- **Multi-Tenant Security Foundation (ODP-001 Option B):** Server-side `tenant_id` resolution, PostgreSQL & Vector DB tenant isolation, AI service `tenant_id` propagation, cross-tenant negative tests.
- **Grounded Hybrid RAG:** Policy document upload, `BM25 + dense` retrieval, exact section citations, missing-info disclosure (`EVAL-01`, `EVAL-02`, `EVAL-07`).
- **Hybrid Orchestration & Response Handler (ODP-003):** Pre-screening + LLM Router, deterministic Calculator, read-only Backend Transaction Lookup, rule-based Escalation, typed provenance validation.
- **Copilot Mode HITL (ODP-005 Option B):** Mandatory staff review/approval UI before any final reply; risk-based escalation flagging.
- **Limited Deterministic Calculator (ODP-006 Option A):** Simple flat-rate & multiplication (`Decimal`, 2 decimals), explicit rounding disclosure, refusal of unconfigured penalty/accrual math.
- **Interactive Dashboard & Market Data (ODP-002 Option B):** CX sentiment/complaint analytics + structured market data (`05_demo_market_data.csv` or Member 4 scraper) with visible `is_live_data` badge.

### 2. Key Dependencies
- User sign-off on `ODP-001`..`ODP-006`, V3.1–V3.3 waiver/recovery, and Tech Stack selections.
- Early API & JSON schema lock between Member 1 (AI), Member 2 (Backend/DB), Member 3 (UI), and Member 4 (Market Data).
- Authorization of synthetic `contracts` dataset (`TCK-1004`) and policy `.pdf` export (or DOCX upload support).

### 3. Explicitly Deferred to Post-MVP (Documented PRD Deviations)
- Self-service API key rotation UI & external embeddable JS chat widget scripts (PRD Pillar 4).
- Automated Live Scraper → Vector DB continuous sync for structured rates (PRD Pillar 1 / MVP Phase 2).
- Reducing-balance interest accruals, fully reconciled amortization schedules, and early repayment penalty formulas (PRD Sec 2 / Pillar 3).
- External Zendesk/Intercom live webhooks (PRD Pillar 3 / FinPilot Sec 4).

### 4. Schedule Risks (16-Day Window: 28 Nov – 13 Dec 2026)
- **Risk 1:** Late ODP/Tech Stack decisions compress actual coding below 12 days before the Dec 11 feature freeze.
- **Risk 2:** Building React/Next.js + full auth/Copilot UI + Dashboard may exceed Member 3's capacity (Streamlit fallback exists in PRD/Plan).
- **Risk 3:** Live Web Scraper delays by Member 4 (mitigated by `05_demo_market_data.csv` fallback per Project Plan Sec 10).
- **Risk 4:** Bilingual Arabic (Egyptian dialect) + English tuning on `TCK-1001..1012` may require iterative prompt/threshold calibration.

### 5. Minimum Acceptance Criteria (Non-Negotiable)
1. **Zero Unreviewed Replies:** System never auto-sends a customer reply or executes a financial action (Policy Sec 5).
2. **Zero Hallucinated Citations/Math:** Every policy claim cites a retrieved chunk; every calculation uses deterministic Python `Decimal`; missing info is explicitly stated (`EVAL-01..08`).
3. **Tenant & Customer Isolation:** Cross-tenant and cross-customer access attempts fail in Backend, Vector DB, and AI tests (`TCK-1009`, `EVAL-06`).
4. **End-to-End Demo Flow:** Upload policy → submit ticket (`Pending` / `Failed` / `Hardship` / `Calc`) → Copilot review + sources → Dashboard CX & Market (`is_live_data`) update.
5. **CALC-03 Rounding-Difference Disclosure (ODP-006):**
   - For `CALC-03` (`principal=10000`, `annual_rate_percent=10`, `months=10`), deterministic output must return exact total = `10,833.33 EGP` and indicative monthly amount = `1,083.33 EGP`.
   - Output must explicitly disclose that 10 rounded installments sum to `10,833.30 EGP` (a `0.03 EGP` rounding difference vs. `10,833.33 EGP`).
   - Output must **not** claim equal rounded installments sum to the total and must **not** present an unsupported reconciled installment schedule or final-installment remainder adjustment.
6. **Response Handler Typed Provenance & Failure Handling (ODP-003):**
   - *Policy claims:* 100% of policy statements must map to retrieved RAG `doc_id` + `section_ref` + text snippet.
   - *Transaction claims:* 100% of payment/status statements must map to an authorized Backend `transaction_api` response (`transaction_id`, `status`, timestamp).
   - *Calculation claims:* 100% of numeric results must map to deterministic Python Calculator output (`result_value`, `formula_used`, `assumptions[]`).
   - *Market claims:* 100% of market-rate statements must map to a persisted `market_data` record with `captured_at`, `source_url`, and `is_live_data`.
   - *Missing/Invalid Evidence:* If any required evidence is missing, timed out, or fails provenance validation, the Response Handler must block unverified claims, transition state to `VALIDATION_FAILED` / `ESCALATED`, set `requires_human_review=true`, and state the exact gap.
7. **Customer Feedback Dashboard Aggregation (ODP-003):**
   - Dashboard aggregates tenant-scoped persisted ticket records and displays at minimum: `total_tickets`, `category_counts`, `sentiment_distribution` (including `very_negative` / `negative` / `neutral` / `positive`), `escalation_count`, and `last_updated_at`.
   - Aggregation counts must match persisted `tenant_id`-scoped DB rows 100% with zero cross-tenant leakage.
   - *Empty/Incomplete Datasets:* When `total_tickets == 0` or optional fields (e.g., `sentiment`) are missing on historical rows, the Dashboard must render explicit zero-state counts (`0`) or `"Not classified / Insufficient data"` labels without fabricated metrics or UI crashes.

---

## Option 3: Minimal Demo-Only Baseline
- Single-tenant demo without `tenant_id` isolation. Violates PRD Sec 5 and creates high architectural rework debt.

---

> **User Approval Status:** `PENDING`
