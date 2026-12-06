# PHASE 1 — Deterministic Demo Runbook (Dec 5 Rehearsal & Dec 6 Committee)

**Data Scope:** 100% Synthetic Demo Data (`TEN-DEMO-01`, `CUS-001`, `TX-9001`, `01_sample_company_policy.md`).

---

## 1. Pre-Flight Startup (5 Minutes Before Demo)

1. Open PowerShell (keep terminal minimized during screen share so API key is never shown):
   ```powershell
   cd C:\Users\GENO\Desktop\FINTICH\FINTECH_CX_MARKET_INTELLIGENCE
   $env:GEMINI_API_KEY = "<SET_VALID_KEY>"
   python run.py
   ```
2. Open `http://localhost:8501` in Chrome.
3. In the left sidebar:
   - Click **Check Backend Health** → confirm `Backend OK: {'status': 'ok'}`.
   - Confirm **AI Mode** shows **Gemini (`gemini-2.5-flash`)** (or **Offline Deterministic Fallback** if demonstrating fallback).
4. Select **Staff — TEN-DEMO-01 (USR-STAFF-01)** → Go to **Tab 2 (Knowledge Base Upload)**:
   - Upload `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` (`company_policy`).
   - Confirm `indexed_chunks: 5` and `status: INDEXED`.

---

## 2. Scenario A — Arabic Customer Chat + TX Lookup + Staff Edit & Approve

1. **Sidebar:** Switch Active Demo Actor to **Customer CUS-001 — TEN-DEMO-01 (USR-CUS-001)**.
2. **Tab 1 (`💬 1. Customer AI Chat`):**
   - Click **➕ New Conversation**.
   - Optional Transaction ID: `TX-9001`.
   - Send Arabic message:
     `أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟`
3. **Observe:**
   - Customer sees `⏳ Pending Human Approval (Draft held in Copilot Queue)` — AI draft is **not** exposed.
   - Expand **Supporting Policy References** to show retrieved Arabic policy section.
4. **Sidebar:** Switch Active Demo Actor to **Staff — TEN-DEMO-01 (USR-STAFF-01)**.
5. **Tab 4 (`✅ 4. Copilot Review Queue`):**
   - Locate the `AWAITING_HUMAN_REVIEW` ticket (`payment_status`, `negative`).
   - Show **Verified Facts** (`TX-9001` status `Pending`, `1250.00 EGP`) and Gemini draft.
   - Edit reply slightly (or keep grounded Arabic text) and click **✏️ Edit & Approve**.
6. **Sidebar:** Switch back to **Customer CUS-001 — TEN-DEMO-01 (USR-CUS-001)** → **Tab 1**:
   - Select the conversation → Click **🔄 Refresh Chat Status**.
   - **Observe:** Reply now shows `✅ Approved by Support Staff` with the edited Arabic response.

---

## 3. Scenario B — English Customer Chat + Deterministic Calculation

1. Stay in **Tab 1** as **Customer CUS-001** (clear Transaction ID hint).
2. Send English message:
   `Calculate total of 6 installments if each installment is 1,250 EGP`
3. **Observe:** Pending status shown (`⏳ Pending Human Approval`).
4. Switch to **Staff — TEN-DEMO-01** → **Tab 4** → Approve the draft (note `7500.00 EGP` calculated by deterministic `Decimal` tool, `ROUND_HALF_UP`).
5. Switch back to **Customer CUS-001** → **Tab 1** → Confirm `✅ Approved by Support Staff` with `7500.00 EGP` and **Verified Calculation** expander.

---

## 4. Scenario C — Fallback Plan if Gemini Returns HTTP 429 (Rate Limit)

If rapid calls trigger Gemini free-tier `HTTP 429`:
- **Automatic Behavior:** `analyze_ticket()` catches `GeminiAPIError` and falls back to `OfflineDeterministicProvider` (`ai_provider_mode="offline_fallback"`).
- **What to Show the Committee:**
  1. Point to the message caption `Provider mode: offline_fallback`.
  2. Show that **RAG retrieval**, **Deterministic Calculator (`7500.00 EGP`)**, **TX-9001 ownership check**, **Provenance Gate**, and **Copilot HITL** all continue working without downtime.
- **Manual Offline Switch (if network is unstable):** Stop `run.py`, unset `$env:GEMINI_API_KEY`, restart `python run.py` → Sidebar shows `Offline Deterministic Fallback`.

---

## 5. Quick Security & Market Highlights (2 Minutes)

- **Tab 6 (Market Intelligence):** Point out the explicit warning `Clearly Labeled Synthetic/Demo Market Data (is_live_data = false)` (Member 4 owns live scraper).
- **Tab 7 (Transaction Lookup):** As `CUS-001`, look up `TX-9001` (succeeds) vs `TX-9002` (blocked `403 CROSS_CUSTOMER_FORBIDDEN`).
- **Tab 3 (Prompt Injection Preset):** Run `TCK-1009` → show `PROMPT_INJECTION_BLOCKED` and `ESCALATED` before any LLM call.
