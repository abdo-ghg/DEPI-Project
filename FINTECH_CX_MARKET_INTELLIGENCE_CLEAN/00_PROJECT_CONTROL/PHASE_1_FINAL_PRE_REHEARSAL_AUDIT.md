# PHASE 1 — Final Pre-Rehearsal Audit (December 5 Readiness)

**Project:** FinTech CX & Market Intelligence SaaS (MVP)  
**Audit Date:** 2026-11-29  
**Target Rehearsal:** December 5, 2026 | **Committee Discussion:** December 6, 2026  
**Frozen Baseline Preserved:** Zero edits made to `src/`, `run.py`, `tests/`, or `PHASE_1_COMMITTEE_PRESENTATION.pptx`.

---

## 1. Executive Summary

All **11** expected project control and presentation deliverables exist on disk and are internally consistent. Previously executed automated verification remains intact (**16/16** `pytest` unit/integration tests PASS; **25/25** evaluation checks PASS; Day 4 E2E & Gemini+RAG runs verified live `gemini-2.5-flash` + automatic `HTTP 429` `offline_fallback`).

**Critical Operational Finding:** `TenantRAGStore` (`src/rag/indexer.py`) is **in-memory only**, and `bootstrap_db()` (`src/api/app.py`) seeds SQLite transactions/market data on startup **without** auto-indexing `01_sample_company_policy.md`. Every restart of `python run.py` requires Staff to upload the policy in **Tab 2** before Customer Chat RAG retrieval will return hits.

**Readiness Decision:** **READY WITH DOCUMENTED RISKS** *(Authorized for December 5 Rehearsal; `DEF-001` interactive Chrome verification + screenshots must be closed on December 5 before December 6).*

---

## 2. Documentation Review Matrix (11 / 11 Present, 0 Missing)

| File | Size | Status | Cross-Check Notes |
|---|---|---|---|
| `PHASE_1_DEFECT_REGISTER.md` | 2,841 B | ✅ Present | Tracks `DEF-001`..`DEF-006` with severity, owner, evidence, and actions. |
| `PHASE_1_REHEARSAL_CHECKLIST.md` | 2,436 B | ✅ Present | 12-step manual Chrome checklist; none marked passed yet. |
| `PHASE_1_DEMO_EVIDENCE_INDEX.md` | 3,571 B | ✅ Present | Links all 14 artifacts accurately. |
| `PHASE_1_DEMO_RUNBOOK.md` | 4,221 B | ✅ Present | Includes Tab 2 policy upload pre-flight, AR/EN flows, and 429 fallback. |
| `PHASE_1_LIVE_DEMO_SCRIPT.md` | 2,512 B | ✅ Present | 8-minute timed script (see Section 6 below for tightness adjustments). |
| `PHASE_1_FINAL_READINESS_AUDIT.md` | 8,392 B | ✅ Present | Evidence-based audit + Day 5 `16/16` pytest run (4.69s). |
| `PHASE_1_DAY6_DEMO_FREEZE_REPORT.md` | 5,546 B | ✅ Present | SHA-256 baseline hashes, Python/package versions, scenario matrix. |
| `PHASE_1_COMMITTEE_QA_MASTER.md` | 9,567 B | ✅ Present | 32 Q&As; accurately states custom Python orchestrator (not LangGraph). |
| `PHASE_1_ARCHITECTURE_DEFENSE.md` | 5,376 B | ✅ Present | Distinguishes Implemented / Tested / Partial / Phase 2 per component. |
| `PHASE_1_COMMITTEE_PRESENTATION.pptx` | 42,733 B | ✅ Present | Verified **9 slides** via `python-pptx`; discloses synthetic scope & sparse RAG. |
| `PHASE_1_DAILY_PROGRESS.md` | 15,316 B | ✅ Present | Tracks Days 1–6 chronologically. |

---

## 3. `DEF-001` Closure Procedure (December 5 Mandatory Walkthrough)

`DEF-001` remains **OPEN** until all 13 steps below are executed in live Google Chrome and screenshots are saved:

| Step | Action | Expected Result | Evidence to Capture | Pass / Fail Criteria |
|---|---|---|---|---|
| **1** | Run `$env:GEMINI_API_KEY="<KEY>"; python run.py` outside sandbox | Uvicorn (`127.0.0.1:8000`) & Streamlit (`localhost:8501`) start with 0 tracebacks | Terminal log excerpt (key masked) | **PASS** if both bind without error |
| **2** | Verify FastAPI health (`http://127.0.0.1:8000/health` or sidebar button) | `{'status': 'ok'}` and AI Mode `Gemini (gemini-2.5-flash)` | Sidebar screenshot | **PASS** if `status == ok` |
| **3** | Open `http://localhost:8501` in Chrome; upload `01_sample_company_policy.md` in Tab 2 as `USR-STAFF-01` | `indexed_chunks: 5`, `status: INDEXED` | Tab 2 success screenshot | **PASS** if `indexed_chunks >= 1` |
| **4** | Switch sidebar actor to `Customer CUS-001`; open **Tab 1 (`💬 1. Customer AI Chat`)** | Chat UI renders with session selector & input | Tab 1 initial screenshot | **PASS** if no Streamlit exceptions |
| **5** | Submit AR message: `أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟` (TX hint `TX-9001`) | Assistant shows `⏳ Pending Human Approval`; draft hidden; policy refs expandable | Screenshot 1 (AR Pending) | **PASS** if draft is NOT exposed |
| **6** | Record `Active Session ID` (`CONV-...`), click **Refresh Chat Status** | Same AR message + pending status remain after rerun | Same `CONV-...` ID visible | **PASS** if history persists |
| **7** | Switch actor to `Staff — TEN-DEMO-01`; open **Tab 4 (`✅ 4. Copilot Review Queue`)** | Pending AR ticket appears with `TX-9001` verified fact & Gemini draft | Screenshot 2 (Copilot Queue) | **PASS** if draft & facts appear |
| **8** | Edit reply text and click **✏️ Edit & Approve** | Status updates to `APPROVED` | Confirmation banner | **PASS** if HTTP 200 & status `APPROVED` |
| **9** | Switch back to `Customer CUS-001` → **Tab 1** → select same `CONV-...` | Same conversation loads | Session ID matches Step 6 | **PASS** if matching `CONV-...` loads |
| **10** | Click **🔄 Refresh Chat Status** | Assistant shows `✅ Approved by Support Staff` + edited AR reply | Screenshot 3 (AR Approved) | **PASS** if edited reply is visible |
| **11** | Repeat essential flow in English (`Calculate total of 6 installments if each installment is 1,250 EGP`) → Staff Approve | `7500.00 EGP` appears after approval with Verified Calculation | Screenshot 4 (EN Calc Approved) | **PASS** if `7500.00 EGP` visible |
| **12** | Test Rejection & Escalation (`❌ Reject` one ticket; `🚨 Escalate` another) | Customer sees revised-response placeholder / specialist escalation notice (no raw draft/notes) | Screenshot 5 (Reject/Escalate) | **PASS** if internal notes/draft hidden |
| **13** | Test Tab 7 `TX-9002` as `CUS-001` + Tab 6 Market warning; save all screenshots | `403 CROSS_CUSTOMER_FORBIDDEN` + `is_live_data = false` warning | Screenshot 6 & 7 saved to `00_PROJECT_CONTROL/` | **PASS** if all 7 screenshots saved |

---

## 4. Verified Defects & Potential Risks

### 4A. Previously Verified Defects (from `PHASE_1_DEFECT_REGISTER.md`)
- **`DEF-001` (HIGH — OPEN):** Interactive Chrome walkthrough + screenshots pending Dec 5.
- **`DEF-002` (MEDIUM — MITIGATED):** No retry/backoff on Gemini `HTTP 429`; automatic `offline_fallback` preserves provenance & HITL.
- **`DEF-003` (LOW — OPEN Phase 2):** Read endpoints (`get_chat_conversation`, `get_transaction`) do not write `AuditLog` entries.
- **`DEF-004` (LOW — OPEN Phase 2):** Tab 1 message caption shows `ai_provider_mode` but omits `ai_fallback_reason`.
- **`DEF-005` (LOW — OPEN Phase 2):** Customer-calling-`review_response` 403 and ignored `tenant_id` body fields verified by code inspection, lack dedicated negative unit tests.
- **`DEF-006` (MEDIUM — DISCLOSED):** Sparse TF-IDF RAG & synthetic-only data (`is_live_data=false`); Member 4 owns live scraper.

### 4B. Newly Identified Risks (Code & Cross-Document Audit)
1. **In-Memory RAG Volatility on Server Restart (`HIGH` for Demo Ops / `MEDIUM` overall — Verified by Code Inspection):** `TenantRAGStore` (`src/rag/indexer.py`) has no disk persistence and `bootstrap_db()` (`src/api/app.py`) does not auto-index `01_sample_company_policy.md`. Restarting `run.py` silently empties RAG until Tab 2 upload is repeated.
2. **Indirect Prompt Injection via Uploaded Policy Documents (`LOW` — Theoretical/Uncovered):** `detect_prompt_injection()` screens `customer_message` only, not RAG snippets (mitigated by no-tool-execution rule + HITL).
3. **Presentation Slide 8 Oral Clarification (`INFORMATIONAL`):** Frozen Slide 8 lists `16/16` & `25/25` without noting `DEF-001` is pending Dec 5; presenter must disclose this verbally.

---

## 5. Emergency Demo Recovery Plan (Frozen Build Only)

| Scenario | Immediate Action | Safe Recovery Procedure | Demo Continues? | Mandatory Committee Disclosure |
|---|---|---|---|---|
| **A: Gemini `HTTP 429`** | Do **not** retry rapidly; let automatic fallback complete | Point to `Provider mode: offline_fallback`; or restart `run.py` without `GEMINI_API_KEY` for clean `offline_deterministic` mode | **YES** | Disclose rate limit triggered `OfflineDeterministicProvider`; RAG, `Decimal` math, & HITL remain active. |
| **B: FastAPI fails to start** | Check port `8000` conflict / terminal traceback | Free port `8000` (or close stale Python processes) and rerun `python run.py` | **YES** (after restart) | If unrecoverable live, switch to Dec 5 screenshots + `verify_day4_e2e.py` evidence. |
| **C: Streamlit fails to start** | Check port `8501` conflict | Run `streamlit run src/frontend/app.py --server.port 8502` against running backend `8000` | **YES** | Note port change only. |
| **D: Browser session fails** | Refresh tab (`F5`); avoid clearing DB | Reopen `http://localhost:8501`, re-select `CONV-...` from dropdown; if live browser stays broken, present Dec 5 backup screenshots | **YES** (via screenshots) | State live browser session failed and show verified Dec 5 rehearsal captures. |
| **E: Demo DB / synthetic data unavailable** | Stop `run.py`, delete `fintech_mvp.db` | Restart `python run.py` (auto-recreates & seeds `03_mock_transactions.csv` & `05_demo_market_data.csv`), then **re-upload `01_sample_company_policy.md` in Tab 2** | **YES** | Confirm synthetic DB was reset and policy re-indexed. |

---

## 6. Revised 8-Minute Demo Schedule

**Audit of existing `PHASE_1_LIVE_DEMO_SCRIPT.md`:**
- **Time sinks / risky steps removed:** Avoid live Tab 2 file upload during the 8-minute clock (complete before committee enters); skip Tab 5 Dashboard charts if behind schedule; avoid rapid back-to-back Gemini calls (<3s apart) to reduce `HTTP 429` risk; skip manual rejection/escalation typing live (show pre-staged or `TCK-1009` preset instead).
- **Strongest E2E workflow:** Arabic `TX-9001` Customer Chat → Staff Copilot Edit & Approve → Customer Approved Visibility, followed by English `6 * 1250 EGP` calculation.

| Time | Segment | Action |
|---|---|---|
| **0:00 – 1:00** | Business & Scope | Slide 2: AR/EN FinTech CX + synthetic-data & non-production disclosure. |
| **1:00 – 2:00** | Architecture | Slide 3: Custom Python hybrid orchestrator (`analyze_ticket()`), Gemini + Offline fallback, HITL (`ODP-005`). |
| **2:00 – 3:45** | Arabic Chat + RAG + TX | Tab 1 (`CUS-001`): Send AR `TX-9001` message → show `⏳ Pending Human Approval` + Policy References. |
| **3:45 – 5:00** | Copilot Edit & Approve | Switch to Staff → Tab 4: Show verified `TX-9001` fact, edit AR reply, click **✏️ Edit & Approve**. |
| **5:00 – 5:45** | Customer Visibility | Switch to `CUS-001` → Tab 1 → **Refresh Chat Status** → show `✅ Approved by Support Staff`. |
| **5:45 – 6:45** | Deterministic Math | Tab 1: Send `Calculate total of 6 installments if each installment is 1,250 EGP` (or show pre-approved `7500.00 EGP`) → highlight Python `Decimal`. |
| **6:45 – 7:30** | Security & Market Label | Tab 7 (`TX-9002` → `403`), Tab 3 (`TCK-1009` → `PROMPT_INJECTION_BLOCKED`), Tab 6 (`is_live_data = false`). |
| **7:30 – 8:00** | Limitations & Close | Slide 9: Sparse TF-IDF, SQLite, `HTTP 429` fallback, Member 4 scraper handoff. |

---

## 7. Top 10 Committee Questions & Defense Guide

1. **Why custom Python orchestration instead of LangGraph?**  
   *Testing:* Architectural honesty. *Honest Answer:* MVP uses `analyze_ticket()` in `src/agents/orchestrator.py` for auditable deterministic gates; LangGraph is not in runtime and is a Phase 2 option. *Avoid:* Saying "We use LangGraph."
2. **Is this truly a multi-agent system?**  
   *Testing:* Buzzword inflation. *Honest Answer:* It is a **hybrid deterministic-plus-LLM pipeline** (pre-screen, LLM router/synthesizer, deterministic tools, terminal provenance gate), not autonomous conversing agents. *Avoid:* Claiming autonomous multi-agent negotiation.
3. **Why sparse TF-IDF RAG?**  
   *Testing:* Technical depth. *Honest Answer:* ChromaDB ONNX embeddings require internet downloads blocked offline; TF-IDF + AR/EN synonyms gives reproducible tenant-isolated retrieval, with dense vectors planned for Phase 2. *Avoid:* Claiming TF-IDF matches dense semantic accuracy.
4. **What happens during Gemini `HTTP 429`?**  
   *Testing:* Production resilience. *Honest Answer:* No retry/backoff in MVP (`DEF-002`); `analyze_ticket()` catches `GeminiAPIError`, switches to `OfflineDeterministicProvider`, and logs `ai_provider_mode="offline_fallback"`. *Avoid:* Hiding fallback or claiming Gemini wrote fallback text.
5. **How is tenant isolation enforced?**  
   *Testing:* Security boundaries. *Honest Answer:* Server-side `TRUSTED_TOKENS` resolves `tenant_id` & `customer_id`; enforced in `TenantRAGStore`, SQLAlchemy queries, and `verify_transaction_ownership()`. *Avoid:* Saying "We instruct the LLM not to leak data."
6. **How is indirect prompt injection addressed?**  
   *Testing:* Uncovered threat vectors. *Honest Answer:* `detect_prompt_injection()` screens customer messages only (not RAG snippets); risk from uploaded docs is mitigated by zero LLM tool execution, provenance checks, and mandatory HITL. *Avoid:* Claiming RAG snippets are regex-sanitized.
7. **Are the evaluation results statistically meaningful?**  
   *Testing:* Scientific rigor. *Honest Answer:* No for production scale—12 synthetic tickets, 8 behavioral cases, and 6 Day 4 runs verify deterministic controls and baseline AR/EN synthesis, not real-world accuracy. *Avoid:* Calling `100%` production-grade accuracy.
8. **Is market data live?**  
   *Testing:* Scope honesty. *Honest Answer:* No; `05_demo_market_data.csv` is synthetic (`is_live_data=false`). Member 4 owns the live scraper. *Avoid:* Implying live scraping is integrated.
9. **Does the calculator support real financial repayment schedules?**  
   *Testing:* Domain accuracy. *Honest Answer:* No; it supports `simple_flat_rate` and `installment_multiplication` in `Decimal` (`ROUND_HALF_UP`) and explicitly refuses reducing-balance, daily accrual, and early-repayment penalties. *Avoid:* Calling it a full amortization engine.
10. **What remains before production deployment?**  
    *Testing:* Maturity awareness. *Honest Answer:* Interactive Chrome sign-off (`DEF-001`), PostgreSQL, IdP/JWT auth, TLS, Gemini retry/paid quota (`DEF-002`), read-access audit logs (`DEF-003`), dense RAG, and Member 4's live scraper. *Avoid:* Claiming MVP is production-ready.

---

## 8. Final Readiness Decision

### Decision: **READY WITH DOCUMENTED RISKS** *(for December 5 Rehearsal)*

**Evidence:** All 11 control docs and 9-slide deck exist; `16/16` pytest tests and `25/25` evaluation checks pass; Day 4 live Gemini + `HTTP 429` fallback + security gates are verified. Not yet ready for December 6 until `DEF-001` is closed on December 5.

---

## 9. Exact Actions Required on December 5

1. Start `$env:GEMINI_API_KEY="<KEY>"; python run.py` outside the sandbox.
2. Upload `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` in **Tab 2** immediately after startup (mandatory due to in-memory `rag_store`).
3. Execute Steps 1–13 of Section 3 (`DEF-001` Closure Procedure) in live Chrome.
4. Capture and save the 7 verification screenshots as committee backup.
5. Do one timed 8-minute dry run using Section 6's revised schedule, pacing Gemini calls (~3–5s apart).
6. Update `DEF-001` status to `CLOSED` in `PHASE_1_DEFECT_REGISTER.md` once screenshots are saved.
