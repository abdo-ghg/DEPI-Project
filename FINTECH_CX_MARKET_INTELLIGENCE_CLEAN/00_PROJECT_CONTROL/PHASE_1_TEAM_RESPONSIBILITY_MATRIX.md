# PHASE 1 — Team Responsibility Matrix & Presentation Review

**Project:** FinTech CX & Market Intelligence SaaS (MVP)  
**Date:** 2026-11-29 (Day 7)

---

## 1. Four-Member Team Responsibility Matrix

| Member | Core Ownership Scope | Concrete MVP Deliverables & Boundaries |
|---|---|---|
| **Member 1 (AI & Evaluation)** | **RAG, Agent/Orchestration Logic, RAG-Agent Integration, AI Evaluation** | `TenantRAGStore` (`src/rag/indexer.py`), custom Python orchestrator `analyze_ticket()` & `_response_handler()` (`src/agents/orchestrator.py`), `GeminiProvider` + `OfflineDeterministicProvider` (`src/agents/gemini_provider.py`), deterministic calculator (`src/tools/calculator.py`), AI evaluation (`run_evaluation.py`), and Day 2–7 audit/evaluation reports. **Does NOT own web scraping.** |
| **Member 2 (Backend & Security)** | **FastAPI Endpoints, Persistence, Auth & Audit Infrastructure** | REST contracts (`src/api/app.py`), SQLAlchemy models (`Ticket`, `AIResponse`, `Transaction`, `MarketData`, `ChatConversation`, `ChatMessage`, `AuditLog` in `src/db/models.py`), `TRUSTED_TOKENS` & ownership checks (`src/security/auth.py`). |
| **Member 3 (Frontend & Demo UX)** | **Streamlit UI, Customer Chat UX, Copilot Queue & Dashboard** | 7-tab Streamlit application (`src/frontend/app.py`), Customer AI Chat UI, Copilot Review Queue controls, CX Analytics Dashboard, and live demo operation. |
| **Member 4 (Market Intelligence Data)** | **Market Data Collection, Web Scraping, Market Analytics Data Preparation** | External competitor scraper implementation (owned exclusively by Member 4), `05_demo_market_data.csv` schema alignment (`source_name`, `product`, `rate_percent`, `fee_egp`, `captured_at`, `source_url`, `is_live_data`), and future live scraper feed handoff. |

---

## 2. Review of Frozen 9-Slide Deck (`PHASE_1_COMMITTEE_PRESENTATION.pptx`)

Reviewed without modifying frozen source code or overwriting the frozen deck:

| Check Area | Finding | How to Address Verbally / In Q&A |
|---|---|---|
| **Unsupported Claims** | None found — synthetic data, non-production status, and `HTTP 429` fallback are explicitly stated. | Reiterate upfront that `25/25` and `16/16` are synthetic MVP checks. |
| **Ambiguous Architecture Labels** | Slide 3 describes the 5-step hybrid pipeline cleanly and does **not** mention LangGraph; however, external project plans referenced LangGraph. | State clearly: MVP uses a custom Python hybrid orchestrator (`analyze_ticket()`); LangGraph is **not** in the MVP runtime. |
| **Missing Explanations** | Slide 8 lists `16/16` and `25/25` concisely without showing that `DEF-001` (interactive Chrome walkthrough) is pending Dec 5. | Disclose `DEF-001` status honestly during Slide 8/9 and show live/screenshot evidence from Dec 5 rehearsal. |
| **Metrics Misunderstanding Risk** | `100%` / `25/25` on small synthetic datasets could be misread as production accuracy. | Frame metrics as *deterministic control & baseline regression verification* on 12 TCK + 8 EVAL synthetic cases. |
| **Likely Committee Challenges** | (1) Gemini `HTTP 429` without retry/backoff (`DEF-002`), (2) Sparse TF-IDF RAG vs. dense vectors, (3) Static `TRUSTED_TOKENS` & SQLite. | Use `PHASE_1_COMMITTEE_QA_MASTER.md` Q8, Q10, Q22, Q25. |
