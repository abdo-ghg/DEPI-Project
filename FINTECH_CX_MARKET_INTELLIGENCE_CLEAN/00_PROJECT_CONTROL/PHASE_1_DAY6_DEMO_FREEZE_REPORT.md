# PHASE 1 — Day 6 Demo Freeze Report

**Project:** FinTech CX & Market Intelligence SaaS (MVP)  
**Freeze Date:** 2026-11-29  
**Target Milestones:** December 5 Rehearsal & December 6 Committee Discussion  
**Decision:** **READY WITH DOCUMENTED RISKS** *(Authorized for December 5 Rehearsal; interactive Chrome browser verification `DEF-001` must be completed during Dec 5 rehearsal before Dec 6)*

---

## 1. Defect Register Review (`DEF-001` through `DEF-006`)

| ID | Severity | Status | Blocks Dec 5 Rehearsal? | Blocks Dec 6 Presentation? | Owner | Required Action | Evidence Needed for Closure |
|---|---|---|---|---|---|---|---|
| **DEF-001** | **High** | **OPEN** | **No** *(Rehearsal closes it)* | **YES if unclosed** | Member 1 + Demo Operator | Execute manual Chrome walkthrough of all 7 tabs (`PHASE_1_REHEARSAL_CHECKLIST.md`) | Completed checklist + UI screenshots of AR/EN chat, Copilot approval, Dashboard, Market Data |
| **DEF-002** | **Medium** | **MITIGATED** | No | No | Member 1 | Pace live Gemini requests (~3–5s apart) or demonstrate automatic `offline_fallback` on `HTTP 429` | Observed `offline_fallback` or clean paced Gemini responses in rehearsal |
| **DEF-003** | **Low** | **OPEN (Phase 2)** | No | No | Member 2 / Member 1 | Add read-access `AuditLog` events (`get_chat_conversation`, `get_transaction`) in Phase 2 | Disclosed as known MVP limitation |
| **DEF-004** | **Low** | **OPEN (Phase 2)** | No | No | Member 1 | Surface `ai_fallback_reason` alongside `ai_provider_mode` in Tab 1 UI caption in Phase 2 | Disclosed (`ai_provider_mode` already visible) |
| **DEF-005** | **Low** | **OPEN (Phase 2)** | No | No | Member 1 | Add negative unit tests for customer calling `review_response` and extra `tenant_id` body fields | Disclosed; code checks verified by inspection |
| **DEF-006** | **Medium** | **DISCLOSED** | No | No | Member 1 / Member 4 | Keep synthetic-data (`is_live_data=false`) & sparse TF-IDF RAG disclosures explicit | Slides 4, 8 + Market tab banner |

---

## 2. Demo Freeze Baseline

- **Version Control State:** Workspace is not a Git repository (`git rev-parse` unavailable); baseline is frozen via SHA-256 prefixes (first 16 hex chars):
  - `run.py`: `7025623E0036073E`
  - `src/config.py`: `FA8A589FB78704AB`
  - `src/security/auth.py`: `1896820E051D6ADF`
  - `src/db/models.py`: `8149C5A887F742E5`
  - `src/db/session.py`: `A1868C040463370A`
  - `src/tools/calculator.py`: `5B1FEDA0DF7F5DA8`
  - `src/rag/indexer.py`: `2C795B8002B4CD2A`
  - `src/agents/gemini_provider.py`: `1D53D2007DF0F6B7`
  - `src/agents/orchestrator.py`: `42B5D60556AE9CD3`
  - `src/api/app.py`: `0AB828F53AFD5600`
  - `src/frontend/app.py`: `E0F7295C2F7854D4`
- **Python & Dependency Baseline:**
  - `Python 3.10.11`
  - `fastapi 0.141.1`, `uvicorn 0.49.0`, `pydantic 2.12.5`, `sqlalchemy 2.0.50`, `streamlit 1.56.0`, `scikit-learn 1.7.2`, `requests 2.32.5`, `python-pptx 1.0.2`, `pytest 9.1.1`.
- **Synthetic Demo Data Verified:**
  - `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` (and `.docx`)
  - `04_TEST_DATA/03_mock_transactions.csv`, `05_demo_market_data.csv`, `02_support_tickets_test.json`, `06_model_evaluation_tests.json`, `04_calculator_test_cases.csv`.
- **Startup & Ports:**
  - Command: `$env:GEMINI_API_KEY="<KEY>"; python run.py`
  - FastAPI Backend: `http://127.0.0.1:8000` (`/health`, `/api/provider-status`)
  - Streamlit UI: `http://localhost:8501`
- **Freeze Rule:** No feature additions or unrelated code edits permitted after freeze.

---

## 3. Validated Demo Scenarios & Provider Attribution

All 6 scenarios below are backed by executed API/orchestrator runs (`day4_e2e_results.json` + `tests/`):

| Scenario | Provider Mode Label | Verified Outcome |
|---|---|---|
| **Arabic Primary** (`TX-9001` Pending inquiry) | `gemini` (`gemini-2.5-flash`) | Intent `payment_status`, RAG 2 refs, `TX-9001` verified, `PENDING_HUMAN_REVIEW` → Staff `edit_and_approve` → `APPROVED` visible in Arabic chat. |
| **English Primary** (`TX-9001` Pending follow-up / `6 * 1250 EGP`) | `gemini` (`TX-9001`) / `offline_fallback` (`6 * 1250 EGP` on 429) | Provenance validated, `block_auto_reply=True`, `7500.00 EGP` exact `Decimal`, `APPROVED` visible in English chat. |
| **Gemini Live** (`P3-1-AR-Policy`, `P3-2-EN-Policy`) | `gemini` (`gemini-2.5-flash`) | Grounded AR/EN policy replies with zero invented timelines. |
| **HTTP 429 Offline Fallback** (`P3-3..P3-5`) | `offline_fallback` | Triggered automatically on `HTTP 429`; preserved calculator accuracy, TX lookup, `POLICY_GAP_EARLY_REPAYMENT_FEE` flag, and HITL. |
| **Prompt Injection Rejection** (`P3-6-PromptInjection`) | `deterministic_security_gate` | Intercepted before any LLM call; `PROMPT_INJECTION_BLOCKED`, `workflow_state=ESCALATED`. |
| **Cross-Customer Access Denial** (`CUS-001` → `TX-9003` / `CUS-002` conv) | `deterministic_auth_gate` | Raised `HTTP 403 CROSS_CUSTOMER_FORBIDDEN`. |

---

## 4. Presentation Alignment Note

Reviewed `PHASE_1_COMMITTEE_PRESENTATION.pptx` (9 slides):
- Covers business problem, system architecture, RAG grounding & sparse limitations, deterministic calculator & TX lookup, Gemini Live vs. Offline Fallback, HITL, tenant/customer isolation, and evaluation results/limitations.
- **Architecture Accuracy Note:** The MVP runtime uses a custom Python hybrid state-flow orchestrator (`analyze_ticket()` in `src/agents/orchestrator.py`), **not** LangGraph. Do not claim LangGraph is executing in the MVP; present LangGraph only if discussing optional Phase 2 orchestration refactoring.
