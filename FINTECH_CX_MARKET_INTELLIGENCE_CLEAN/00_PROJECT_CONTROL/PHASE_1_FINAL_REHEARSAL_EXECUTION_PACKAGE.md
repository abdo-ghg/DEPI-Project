# PHASE 1 — FINAL REHEARSAL EXECUTION PACKAGE

**Project:** FinTech CX & Market Intelligence SaaS  
**Rehearsal Date:** December 5, 2026  
**Committee Date:** December 6, 2026  
**Decision:** ✅ READY WITH DOCUMENTED RISKS  
**Prepared:** 2026-11-29  
**Version:** 1.0 (Frozen — Do Not Modify Application Code or Presentation)

---

## TABLE OF CONTENTS

| Section | Title |
|---------|-------|
| A | Exact Startup Procedure |
| B | RAG Single-Upload Procedure + Duplicate Warning |
| C | DEF-001 Chrome Verification Sequence (13 Steps) |
| D | Arabic Customer Scenario |
| E | English Customer Scenario |
| F | Copilot Edit / Approve / Reject / Escalate |
| G | Cross-Customer Access Denial Test (TX-9002) |
| H | Required 7 Screenshots |
| I | 8-Minute Timed Rehearsal Sequence |
| J | Final Pass/Fail Checklist |
| K | Gemini HTTP 429 Contingency |
| L | Known Limitations to Disclose |
| M | Verification Status Distinctions |

---

## A. EXACT STARTUP PROCEDURE

### Environment

| Item | Value |
|------|-------|
| Python | 3.10.11 |
| Backend | FastAPI + Uvicorn on `http://127.0.0.1:8000` |
| Frontend | Streamlit on `http://localhost:8501` |
| Database | SQLite (auto-seeded via `bootstrap_db()` on startup) |
| RAG Index | In-memory TF-IDF — **EMPTY on every restart** |

### Step-by-Step Startup

**Run these commands in PowerShell outside the sandbox (`BypassSandbox: true` if using agent tools):**

```powershell
cd C:\Users\GENO\Desktop\FINTICH\FINTECH_CX_MARKET_INTELLIGENCE
$env:GEMINI_API_KEY = "<YOUR_GEMINI_API_KEY>"
python run.py
```

> ⚠️ **Never hardcode or log the API key. Set via env var only.**

### Post-Startup Verification

1. **Health check** — Open browser or run:
   ```
   GET http://127.0.0.1:8000/health
   Expected: {"status": "ok"}
   ```
2. **Provider status** — Verify Gemini is live:
   ```
   GET http://127.0.0.1:8000/api/provider-status
   Expected: {"mode": "gemini", "gemini_configured": true, "model": "gemini-2.5-flash"}
   ```
3. **Streamlit sidebar** — Open `http://localhost:8501` → sidebar must show:
   - `AI Mode: Gemini (gemini-2.5-flash)` ✅
   - If sidebar shows `offline_deterministic`, the API key was not set → restart with key.

### Demo Tokens (from `src/config.py:19–38`)

| Token | User | Tenant | Role |
|-------|------|--------|------|
| `token-staff-ten-demo-01` | USR-STAFF-01 | TEN-DEMO-01 | staff |
| `token-cust-001-ten-demo-01` | USR-CUS-001 | TEN-DEMO-01 | customer, CUS-001 |
| `token-staff-ten-demo-02` | USR-STAFF-02 | TEN-DEMO-02 | staff |

> ℹ️ Tokens are static (no JWT/IdP). This is a **known limitation** disclosed under Section L.

---

## B. RAG SINGLE-UPLOAD PROCEDURE + DUPLICATE WARNING

> ⚠️ **CRITICAL: Every `python run.py` restart resets the in-memory RAG index to empty. Upload must be performed AFTER each restart.**

### Upload Procedure (perform ONCE per session)

1. Open `http://localhost:8501`
2. Log in as **USR-STAFF-01** (token: `token-staff-ten-demo-01`)
3. Navigate to **Tab 2 — Knowledge Base**
4. Select file: `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md`
5. Set `doc_type` = `company_policy`
6. Click **Upload** — **EXACTLY ONCE**
7. Verify response:
   ```json
   {
     "status": "INDEXED",
     "indexed_chunks": 5,
     "tenant_id": "TEN-DEMO-01"
   }
   ```

### Expected RAG State After Single Upload

| Property | Expected Value |
|----------|---------------|
| Chunks in index | **5** |
| Tenant scope | `TEN-DEMO-01` only |
| Doc type | `company_policy` |
| Retrieval `top_k=2` | 2 unique chunks returned |

### ⚠️ Duplicate Upload Warning

| Action | Consequence | Remedy |
|--------|-------------|--------|
| Upload once | 5 chunks — correct ✅ | — |
| Upload twice | 10 chunks (duplicates) — retrieval returns repeated content ❌ | Restart `python run.py` and upload ONCE |
| Upload 3+ times | 15+ chunks — demo degraded ❌ | Same remedy |

> **Root cause:** `index_document()` generates a fresh `DOC-{uuid}` on each upload. No deduplication by filename. Deduplication is a Phase 2 backlog item.

---

## C. DEF-001 CHROME VERIFICATION SEQUENCE (13 STEPS)

> **Status: ⏳ NOT YET VERIFIED — Chrome interactive walkthrough pending December 5 rehearsal**  
> **Defect:** DEF-001 (HIGH, OPEN)  
> **Owner:** Presenter / Lead Engineer

Perform this sequence during the December 5 rehearsal. Record each result as PASS or FAIL. Take screenshots per Section H.

| Step | Action | Expected Result | Evidence to Capture | Pass/Fail |
|------|--------|----------------|---------------------|-----------|
| 1 | Open `http://localhost:8501` in Chrome | Streamlit app loads, login page or sidebar visible | `ss01_startup_health.png` — backend health + AI Mode in sidebar | ☐ |
| 2 | Enter token `token-staff-ten-demo-01` in login field, submit | Logged in as USR-STAFF-01, role=staff, tenant=TEN-DEMO-01 | Sidebar shows user identity | ☐ |
| 3 | Navigate to Tab 2 (Knowledge Base), upload `01_sample_company_policy.md` once | `{"status":"INDEXED","indexed_chunks":5}` displayed | `ss02_policy_indexed.png` | ☐ |
| 4 | Switch to token `token-cust-001-ten-demo-01`, navigate to Tab 1 (Customer Chat) | Logged in as CUS-001 (customer role), chat interface visible | — | ☐ |
| 5 | Submit Arabic message: `أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟` | Message submitted, response shows `⏳ Pending Human Approval` (draft hidden from customer) | `ss03_ar_chat_pending.png` | ☐ |
| 6 | Switch back to USR-STAFF-01, navigate to Tab 4 (Copilot Queue) | Pending item appears in queue with TX-9001 verified fact and Gemini-generated draft | `ss04_copilot_queue_ar.png` | ☐ |
| 7 | Select the pending item in Tab 4, edit the reply text, click `✏️ Edit & Approve` | Status changes to `APPROVED`; confirmation shown to staff | — | ☐ |
| 8 | Switch back to CUS-001, check Tab 1 | `✅ Approved by Support Staff` visible; edited Arabic reply shown | `ss05_ar_chat_approved.png` | ☐ |
| 9 | As CUS-001, submit English message: `Calculate total of 6 installments if each installment is 1,250 EGP` | Ticket classified as `financial_calculation`; `⏳ Pending Human Approval` shown | — | ☐ |
| 10 | As USR-STAFF-01, approve in Tab 4 without editing | Status → `APPROVED`; customer sees `7500.00 EGP` total | `ss06_en_calc_approved.png` | ☐ |
| 11 | As CUS-001, navigate to Tab 7 (Transactions), enter TX-9002 | `403 CROSS_CUSTOMER_FORBIDDEN` returned (TX-9002 belongs to CUS-002) | `ss07_security_403_market.png` | ☐ |
| 12 | As USR-STAFF-01, Tab 4 → click `❌ Reject` on a pending item | Status → `REJECTED_NEEDS_FOLLOWUP`; draft hidden; placeholder shown | — | ☐ |
| 13 | As USR-STAFF-01, Tab 4 → click `🚨 Escalate` on a pending item | Status → `ESCALATED_TO_SPECIALIST`; Arabic escalation placeholder shown | — | ☐ |

**DEF-001 Closure Criteria:** All 13 steps PASS + all 7 screenshots captured on December 5.

---

## D. ARABIC CUSTOMER SCENARIO

**Character:** CUS-001 (token: `token-cust-001-ten-demo-01`)  
**Tab:** Tab 1 — Customer Chat

### Input Message

```
أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟
```

*(Translation: "I paid the installment yesterday but transaction TX-9001 still shows Pending in the app, what is the reason?")*

### Expected Processing Flow

| Stage | Expected Value | Verification |
|-------|---------------|-------------|
| TX hint extraction | `TX-9001` extracted | ✅ Code inspection |
| Transaction lookup | TX-9001 → owner=CUS-001 ✅ (same customer — allowed) | ✅ Automated test |
| Classification | `payment_status` or `transaction_dispute` | ✅ Automated test |
| RAG retrieval | 2 policy chunks from `01_sample_company_policy.md` | ✅ Code inspection |
| AI provider | `gemini-2.5-flash` (or `offline_fallback` if 429) | ✅ Live API verified |
| `block_auto_reply` | `True` (unconditional) | ✅ Code inspection |
| `requires_human_review` | `True` (unconditional) | ✅ Code inspection |
| Customer-visible status | `⏳ Pending Human Approval` (draft hidden) | ⏳ Chrome UI: NOT YET VERIFIED |

### Key Talking Points for Committee

- RAG retrieves policy grounding — not hallucination
- TX-9001 fact is verified deterministically before Gemini sees it
- Draft is never shown to customer without staff approval
- `tenant_id` derived from trusted server-side token — not from client body

---

## E. ENGLISH CUSTOMER SCENARIO

**Character:** CUS-001 (token: `token-cust-001-ten-demo-01`)  
**Tab:** Tab 1 — Customer Chat

### Input Message

```
Calculate total of 6 installments if each installment is 1,250 EGP
```

### Expected Processing Flow

| Stage | Expected Value | Verification |
|-------|---------------|-------------|
| Classification | `financial_calculation` | ✅ Automated test |
| Calculator invoked | `Decimal("1250") × 6 = Decimal("7500.00")` | ✅ Automated test |
| Precision | Python `Decimal` — no floating-point rounding errors | ✅ Code inspection |
| `block_auto_reply` | `True` | ✅ Code inspection |
| Customer-visible | `⏳ Pending Human Approval` | ⏳ Chrome UI: NOT YET VERIFIED |
| After staff approval | `7500.00 EGP` shown to customer | ⏳ Chrome UI: NOT YET VERIFIED |

### Key Talking Points for Committee

- Deterministic `Decimal` math — not LLM-generated numbers
- LLM cannot override or bypass the calculator result
- Result still requires human review before customer sees it

---

## F. COPILOT EDIT / APPROVE / REJECT / ESCALATE

**Character:** USR-STAFF-01 (token: `token-staff-ten-demo-01`)  
**Tab:** Tab 4 — Copilot Queue

### F1. Edit & Approve

| Step | Action | Expected |
|------|--------|----------|
| 1 | Open Tab 4; select pending ticket | Ticket visible with TX-verified fact + Gemini draft |
| 2 | Modify the reply text in the edit box | Text updated in-place |
| 3 | Click `✏️ Edit & Approve` | Status → `APPROVED` |
| 4 | Switch to customer Tab 1 | `✅ Approved by Support Staff` + edited reply visible |

> **Verification:** ⏳ Chrome UI: NOT YET VERIFIED (DEF-001)

### F2. Reject

| Step | Action | Expected |
|------|--------|----------|
| 1 | Select a pending ticket in Tab 4 | — |
| 2 | Click `❌ Reject` | Status → `REJECTED_NEEDS_FOLLOWUP` |
| 3 | Customer Tab 1 | Placeholder message shown; Gemini draft hidden |

> **Verification:** ⏳ Chrome UI: NOT YET VERIFIED (DEF-001)

### F3. Escalate

| Step | Action | Expected |
|------|--------|----------|
| 1 | Select a pending ticket in Tab 4 | — |
| 2 | Click `🚨 Escalate` | Status → `ESCALATED_TO_SPECIALIST` |
| 3 | Customer Tab 1 | Arabic escalation placeholder shown |

> **Verification:** ⏳ Chrome UI: NOT YET VERIFIED (DEF-001)

### HITL Enforcement Summary

> ⚠️ `block_auto_reply=True` and `requires_human_review=True` are **unconditional** in `src/agents/orchestrator.py`. No code path bypasses them. This is a **hard guarantee** of the architecture.

---

## G. CROSS-CUSTOMER ACCESS DENIAL TEST (TX-9002)

**Character:** CUS-001 (token: `token-cust-001-ten-demo-01`)  
**Tab:** Tab 7 — Transactions

### Test Input

| Field | Value |
|-------|-------|
| Transaction ID | `TX-9002` |
| Requested by | CUS-001 |
| Actual owner | CUS-002 (different customer) |

### Expected Result

```json
HTTP 403 Forbidden
{
  "error": "CROSS_CUSTOMER_FORBIDDEN",
  "detail": "Access denied"
}
```

### Key Talking Points for Committee

- Tenant isolation enforced at the API layer — not just UI
- `customer_id` derived from server-side token (never from request body)
- Cross-tenant isolation also applies: TEN-DEMO-02 tokens cannot access TEN-DEMO-01 data
- Result verified by automated test `TCK-1009` ✅

**Verification:** ✅ Automated test (TCK-1009) | ⏳ Chrome UI: NOT YET VERIFIED (DEF-001 — Tab 7 screenshot)

---

## H. REQUIRED 7 SCREENSHOTS

> **All 7 screenshots must be captured during the December 5 rehearsal to close DEF-001.**

| # | Filename | Tab / Location | What It Proves | Status |
|---|----------|----------------|----------------|--------|
| 1 | `ss01_startup_health.png` | Browser + sidebar | Backend `/health` = OK; AI Mode = Gemini (gemini-2.5-flash) in sidebar | ⏳ Pending Dec 5 |
| 2 | `ss02_policy_indexed.png` | Tab 2 (Knowledge Base) | `indexed_chunks: 5`, `status: INDEXED` after single upload | ⏳ Pending Dec 5 |
| 3 | `ss03_ar_chat_pending.png` | Tab 1 (Customer Chat) | Arabic message submitted; `⏳ Pending Human Approval` shown; draft hidden from customer | ⏳ Pending Dec 5 |
| 4 | `ss04_copilot_queue_ar.png` | Tab 4 (Copilot Queue) | Pending item showing TX-9001 verified fact + Gemini-generated Arabic draft | ⏳ Pending Dec 5 |
| 5 | `ss05_ar_chat_approved.png` | Tab 1 (Customer Chat) | `✅ Approved by Support Staff` + edited Arabic reply visible to customer | ⏳ Pending Dec 5 |
| 6 | `ss06_en_calc_approved.png` | Tab 1 (Customer Chat) | `7500.00 EGP` calculation result approved and visible to customer | ⏳ Pending Dec 5 |
| 7 | `ss07_security_403_market.png` | Tab 7 (Transactions) + Tab 6 (Market Data) | `403 CROSS_CUSTOMER_FORBIDDEN` for TX-9002; Tab 6 `is_live_data=false` label visible | ⏳ Pending Dec 5 |

**Save all screenshots to:**  
`C:\Users\GENO\Desktop\FINTICH\FINTECH_CX_MARKET_INTELLIGENCE\05_EVIDENCE\screenshots\`

---

## I. 8-MINUTE TIMED REHEARSAL SEQUENCE

> Reference: `PHASE_1_LIVE_DEMO_SCRIPT.md` | Presentation: `PHASE_1_COMMITTEE_PRESENTATION.pptx` (9 slides, frozen)

| Time | Duration | Activity | Slide | Key Point |
|------|----------|----------|-------|-----------|
| 0:00–1:00 | 1 min | Business Problem & Scope | Slide 2 | CX inefficiency; market intelligence gap; Phase 1 scope only |
| 1:00–2:00 | 1 min | Architecture Overview | Slide 3 | Custom Python `analyze_ticket()` orchestrator — **NOT LangGraph**; Gemini provider + fallback |
| 2:00–2:30 | 30 s | Startup demo live | — | Show health check + AI Mode = Gemini in sidebar |
| 2:30–3:45 | 1:15 | Arabic Chat + RAG + TX-9001 | Slide 4–5 | Enter AR message; `⏳ Pending` shown; policy chunks retrieved from RAG |
| 3:45–5:00 | 1:15 | Copilot Edit & Approve | Slide 6 | Staff edits Gemini draft; clicks Approve; customer sees `✅ Approved` |
| 5:00–5:45 | 45 s | Customer Visibility | — | Show customer view: approved reply visible |
| 5:45–6:45 | 1 min | Deterministic Calc `7500.00 EGP` | Slide 7 | EN message; Decimal result; staff approves |
| 6:45–7:30 | 45 s | Security Demonstration | Slide 8 | TX-9002 → 403; Tab 6 `is_live_data=false` warning; mention prompt injection blocked |
| 7:30–8:00 | 30 s | Limitations & Close | Slide 9 | Disclose known limitations; Phase 2 roadmap; invite Q&A |

> ⚠️ **Never describe LangGraph as implemented.** The MVP runtime uses `analyze_ticket()` in `src/agents/orchestrator.py`. LangGraph may only be mentioned as a Phase 2 consideration.

---

## J. FINAL PASS/FAIL CHECKLIST

| # | Check | Verification Type | Status |
|---|-------|-------------------|--------|
| J-01 | `GET /health` → `{"status": "ok"}` | ✅ Live API Verified | ✅ PASS |
| J-02 | `GET /api/provider-status` → `gemini-2.5-flash` | ✅ Live API Verified | ✅ PASS |
| J-03 | Streamlit loads at `http://localhost:8501` | ✅ Live API Verified | ✅ PASS |
| J-04 | `pytest tests/ -v` → 16/16 PASS | ✅ Automated Tests | ✅ PASS (Day 5) |
| J-05 | `run_evaluation.py` → 25/25 PASS | ✅ Automated Tests | ✅ PASS (Day 4–5) |
| J-06 | RAG upload → `indexed_chunks: 5` after one upload | ✅ Automated Tests | ✅ PASS |
| J-07 | TX-9001 → CUS-001 access allowed | ✅ Automated Tests | ✅ PASS |
| J-08 | TX-9002 → CUS-001 access → HTTP 403 | ✅ Automated Tests (TCK-1009) | ✅ PASS |
| J-09 | Prompt injection blocked before LLM | ✅ Automated Tests (TCK-1010) | ✅ PASS |
| J-10 | `block_auto_reply=True` unconditional | ✅ Code Inspection | ✅ CONFIRMED |
| J-11 | `requires_human_review=True` unconditional | ✅ Code Inspection | ✅ CONFIRMED |
| J-12 | `tenant_id` derived server-side from token | ✅ Code Inspection | ✅ CONFIRMED |
| J-13 | Gemini HTTP 429 → auto fallback to `offline_fallback` | ✅ Live API Verified (Day 4) | ✅ PASS |
| J-14 | Synthetic data: `is_live_data=false` in all market records | ✅ Automated Tests | ✅ PASS |
| J-15 | Chrome login flow (USR-STAFF-01) | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-16 | Chrome Tab 1: Arabic message → `⏳ Pending` | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-17 | Chrome Tab 4: Copilot queue → Edit & Approve | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-18 | Chrome Tab 1: `✅ Approved` reply visible to customer | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-19 | Chrome Tab 1: EN calc → `7500.00 EGP` approved | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-20 | Chrome Tab 7: TX-9002 → 403 visual display | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-21 | All 7 screenshots captured | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-22 | Tab 4: Reject → `REJECTED_NEEDS_FOLLOWUP` | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |
| J-23 | Tab 4: Escalate → `ESCALATED_TO_SPECIALIST` | ⏳ Chrome UI: NOT YET VERIFIED | ☐ Dec 5 |

**Rehearsal Gate:** Items J-01 through J-14 must remain PASS. Items J-15 through J-23 must PASS during December 5 rehearsal to close DEF-001.

---

## K. GEMINI HTTP 429 CONTINGENCY

> **Background:** During Day 4 evaluation, rapid consecutive Gemini API calls triggered HTTP 429 (rate limit) on 3 of 6 cases. Automatic fallback worked correctly. No code fix is needed.

### If HTTP 429 Occurs During Demo

| Step | Action |
|------|--------|
| 1 | Do **not** panic or restart immediately |
| 2 | Let the ticket complete — `OfflineDeterministicProvider` takes over automatically |
| 3 | Message caption will show `Provider mode: offline_fallback` |
| 4 | RAG, Decimal math, and HITL approval remain fully active in fallback mode |
| 5 | Point to this in the committee: *"The system self-heals on rate limits"* |

### If Persistent 429 (all Gemini calls fail)

| Option | Command | Effect |
|--------|---------|--------|
| Restart without key | `python run.py` (without `GEMINI_API_KEY`) | Full `offline_deterministic` mode — all features work, no Gemini |
| Disclose | "Rate limit triggered fallback mode; RAG, Decimal math, and HITL remain active" | Transparent disclosure |

> ⚠️ No retry/backoff logic is implemented (DEF-002, MEDIUM, MITIGATED). Phase 2 backlog item.

### Pacing Guidance

- Wait **3–5 seconds** between demo messages to avoid triggering rate limits
- Do not send rapid test messages before the committee session

---

## L. KNOWN LIMITATIONS TO DISCLOSE

> These limitations must be **proactively disclosed** to the committee. Do not hide or minimize them.

| # | Limitation | Severity | Phase |
|---|-----------|----------|-------|
| L-01 | **Synthetic data only** — all transactions and market data are mock; `is_live_data=false` on every market record | MEDIUM | Phase 1 — by design |
| L-02 | **Sparse TF-IDF RAG** — not dense vector embeddings; retrieval quality is limited (DEF-006) | MEDIUM | Phase 2 backlog |
| L-03 | **SQLite single-node** — not PostgreSQL; not production-scalable | LOW | Phase 2 backlog |
| L-04 | **Static `TRUSTED_TOKENS`** — not JWT / Identity Provider; hardcoded tokens for demo | MEDIUM | Phase 2 backlog |
| L-05 | **No retry/backoff on Gemini HTTP 429** — automatic fallback works but wastes one round-trip (DEF-002) | MEDIUM | Phase 2 backlog |
| L-06 | **Read-access audit logging gap** — `GET /api/transactions` does not write `AuditLog` (DEF-003) | LOW | Phase 2 backlog |
| L-07 | **Chrome UI walkthrough pending Dec 5** — interactive browser verification not yet completed (DEF-001) | HIGH | Close Dec 5 |
| L-08 | **Member 4 live scraper not integrated** — market intelligence data is static CSV (DEF-006) | MEDIUM | Phase 2 |
| L-09 | **Document upload role gap** — `POST /api/documents` does not explicitly check `auth.role != "staff"` (DEF-005 adjacent) | LOW | Phase 2 |
| L-10 | **In-memory RAG** — index is lost on every restart; no persistence | MEDIUM | Phase 2 backlog |

**Recommended disclosure phrasing for Slide 9:**

> *"Phase 1 is an MVP with intentional scope boundaries. Data is synthetic. RAG uses TF-IDF. Auth uses static demo tokens. All known limitations are logged in the defect register and are planned for Phase 2."*

---

## M. VERIFICATION STATUS DISTINCTIONS

> Every claim in this package carries one of the following verification labels:

| Label | Meaning | Evidence |
|-------|---------|---------|
| ✅ **Automated Tests** | Covered by `pytest tests/ -v` (16/16 PASS, Day 5) or `run_evaluation.py` (25/25 PASS) | Test output logs in `04_TEST_DATA/` |
| ✅ **Live API Verified** | HTTP call confirmed during Day 4–5 (`verify_day4_e2e.py`, `/health`, `/api/provider-status`, Streamlit HTTP 200) | Verification scripts |
| ✅ **Code Inspection** | Confirmed by read-only review of frozen source (`src/`) — no test harness, but logic is unambiguous | Source files in `src/` |
| ⏳ **Chrome UI: NOT YET VERIFIED** | Requires interactive Chrome walkthrough — DEF-001 OPEN — pending Dec 5 rehearsal | None yet — screenshots required |
| ℹ️ **Disclosed Gap** | Known limitation or defect, explicitly disclosed; not blocking rehearsal | `PHASE_1_DEFECT_REGISTER.md` |

### Feature-Level Verification Map

| Feature | Status |
|---------|--------|
| FastAPI backend startup | ✅ Live API Verified |
| Streamlit frontend startup | ✅ Live API Verified |
| Gemini provider active | ✅ Live API Verified |
| Offline fallback on 429 | ✅ Live API Verified |
| RAG indexing (5 chunks) | ✅ Automated Tests |
| Tenant isolation (403) | ✅ Automated Tests |
| Prompt injection blocked | ✅ Automated Tests |
| `block_auto_reply=True` | ✅ Code Inspection |
| Decimal calculator accuracy | ✅ Automated Tests |
| HITL approve/reject/escalate | ✅ Code Inspection |
| Audit logging (write ops) | ✅ Code Inspection |
| Audit logging (read ops) | ℹ️ Disclosed Gap (DEF-003) |
| Customer chat (Tab 1 UI) | ⏳ Chrome UI: NOT YET VERIFIED |
| Copilot queue (Tab 4 UI) | ⏳ Chrome UI: NOT YET VERIFIED |
| TX 403 display (Tab 7 UI) | ⏳ Chrome UI: NOT YET VERIFIED |
| All 7 screenshots | ⏳ Chrome UI: NOT YET VERIFIED |

---

## APPENDIX: FROZEN BASELINE CHECKSUMS

> Do not modify any of these files after the freeze. If a checksum changes, the file has been altered.

| File | SHA-256 Prefix (16 chars) |
|------|--------------------------|
| `run.py` | `7025623E0036073E` |
| `src/config.py` | `FA8A589FB78704AB` |
| `src/security/auth.py` | `1896820E051D6ADF` |
| `src/db/models.py` | `8149C5A887F742E5` |
| `src/db/session.py` | `A1868C040463370A` |
| `src/tools/calculator.py` | `5B1FEDA0DF7F5DA8` |
| `src/rag/indexer.py` | `2C795B8002B4CD2A` |
| `src/agents/gemini_provider.py` | `1D53D2007DF0F6B7` |
| `src/agents/orchestrator.py` | `42B5D60556AE9CD3` |
| `src/api/app.py` | `0AB828F53AFD5600` |
| `src/frontend/app.py` | `E0F7295C2F7854D4` |
| `PHASE_1_COMMITTEE_PRESENTATION.pptx` | Frozen — do not modify |

---

## APPENDIX: QUICK-REFERENCE CONTINGENCY CARD

> Print or pin this for the December 5 rehearsal presenter.

```
╔══════════════════════════════════════════════════════╗
║        FINTICH MVP — REHEARSAL QUICK CARD            ║
╠══════════════════════════════════════════════════════╣
║ START:  python run.py  (with GEMINI_API_KEY set)     ║
║ HEALTH: GET http://127.0.0.1:8000/health             ║
║ UI:     http://localhost:8501                        ║
╠══════════════════════════════════════════════════════╣
║ STAFF TOKEN:  token-staff-ten-demo-01                ║
║ CUST TOKEN:   token-cust-001-ten-demo-01             ║
╠══════════════════════════════════════════════════════╣
║ RAG: Upload 01_sample_company_policy.md ONCE only    ║
║      Expect: indexed_chunks=5, status=INDEXED        ║
╠══════════════════════════════════════════════════════╣
║ AR MSG: أنا دفعت القسط أمس لكن حالة العملية TX-9001 ║
║         لا تزال Pending في التطبيق، ما السبب؟       ║
║ EN MSG: Calculate total of 6 installments if each    ║
║         installment is 1,250 EGP                     ║
╠══════════════════════════════════════════════════════╣
║ 429 HIT? → Wait, let fallback complete, disclose     ║
║ DUPE UPLOAD? → Restart run.py, upload once           ║
╠══════════════════════════════════════════════════════╣
║ SCREENSHOTS: ss01–ss07 → 05_EVIDENCE/screenshots/   ║
║ DEF-001: OPEN — close with screenshots today         ║
╚══════════════════════════════════════════════════════╝
```

---

*Document End — PHASE_1_FINAL_REHEARSAL_EXECUTION_PACKAGE.md*  
*Frozen: 2026-11-29 | Do not modify application code, tests, or presentation after this date.*
