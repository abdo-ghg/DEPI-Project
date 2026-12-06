# PHASE 1 — Timed Live Demonstration Script (8 Minutes)

**Target Duration:** 7–10 minutes (paced to avoid Gemini `HTTP 429` burst)  
**Pre-Condition:** `python run.py` running outside sandbox, `01_sample_company_policy.md` pre-indexed in Tab 2, Chrome open at `http://localhost:8501`.

---

| Time | Segment | Exact Action & Talking Points |
|---|---|---|
| **0:00 – 1:00** | **1. Business Problem & Scope** | Show Slide 2 (`PHASE_1_COMMITTEE_PRESENTATION.pptx`). State: FinTech support teams need bilingual AR/EN assistance without hallucinated fees or unauthorized data leaks. Disclose upfront: MVP runs on synthetic data and is not production-ready. |
| **1:00 – 2:00** | **2. Architecture Overview** | Show Slide 3 / `PHASE_1_ARCHITECTURE_DIAGRAM.md`. Explain custom Python hybrid orchestrator (`analyze_ticket()`), `GeminiProvider` + `OfflineDeterministicProvider` fallback, deterministic `Decimal` calculator, and mandatory HITL (`ODP-005`). |
| **2:00 – 3:45** | **3. Arabic Customer Chat & RAG** | In Streamlit **Tab 1**, select `Customer CUS-001` and send: `أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟` (`TX-9001`). Show `⏳ Pending Human Approval`, `Provider mode`, and **Supporting Policy References** expander. |
| **3:45 – 5:00** | **4. Deterministic Math / TX Lookup** | Send English calculation in Tab 1: `Calculate total of 6 installments if each installment is 1,250 EGP`. Point out `7500.00 EGP` is computed by Python `Decimal` (`ROUND_HALF_UP`), never by the LLM. |
| **5:00 – 6:30** | **5. Copilot Review & Customer Visibility** | Switch sidebar actor to `Staff — TEN-DEMO-01`. Open **Tab 4 (Copilot Review Queue)**. Show **Verified Facts** (`TX-9001` Pending, `1250.00 EGP`), edit the Arabic reply, click **✏️ Edit & Approve**. Switch back to `Customer CUS-001` → **Tab 1** → **Refresh Chat Status** → show `✅ Approved by Support Staff`. |
| **6:30 – 7:30** | **6. Security & Fallback Demo** | In **Tab 7**, show `CUS-001` blocked on `TX-9002` (`403 CROSS_CUSTOMER_FORBIDDEN`). In **Tab 3**, run `TCK-1009` preset → show `PROMPT_INJECTION_BLOCKED` (`ESCALATED`). Mention automatic `offline_fallback` if Gemini returns `HTTP 429`. |
| **7:30 – 8:30** | **7. Market Label, Limitations & Next Steps** | Open **Tab 6** to show `is_live_data = false` synthetic warning (Member 4 owns live scraper). Close with Slide 9: sparse RAG, SQLite, and Phase 2 hardening path. |
