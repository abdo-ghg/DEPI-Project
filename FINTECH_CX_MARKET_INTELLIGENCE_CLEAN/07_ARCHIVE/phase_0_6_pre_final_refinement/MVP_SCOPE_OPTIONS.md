# MVP Scope Options (PRD vs. Project Plan Reconciliation)

> **Status:** `PHASE 0.6 – SCOPE RECONCILIATION & DECISION PREPARATION – PENDING USER APPROVAL`  
> **Date:** 2026-11-28  
> **Timeline Context:** Project Plan targets a 16-day delivery window (28 Nov – 13 Dec 2026, feature freeze 11 Dec).

---

## Option 1: Strict Full-PRD Baseline
- **Includes:** Full Multi-Tenancy (`TenantID` + API Key Mgmt + Embeddable Chat Widget Scripts), Live Web Scraper auto-syncing into Vector DB, Hybrid RAG (BM25 + Dense on ChromaDB/FAISS/Qdrant), Deterministic Calculator (loans, installments, accruals, early repayment penalties), Escalation Webhooks.
- **Excludes:** Transaction Lookup (unless added separately).
- **Risk Assessment:** 🔴 **Very High Risk** for a 16-day sprint (28 Nov – 13 Dec). Also lacks approved formulas for accruals/penalties and breaks `TCK-1001..1004, 1011` if Transaction Lookup is excluded.

---

## Option 2: Recommended Reconciled MVP Baseline (Balanced PRD + Project Plan)
- **Keeps PRD Core Integrity:**
  - `tenant_id` logical isolation in PostgreSQL + isolated Vector DB filtering/collections (ODP-001 Option B).
  - Grounded Hybrid RAG (`BM25` + dense) with strict section citations.
  - Deterministic Python Calculator for approved basic formulas (`CALC-01..03`, `EVAL-05`), explicitly refusing unconfigured penalty/accrual math (ODP-006 Option A).
  - Interactive Dashboard with Customer CX metrics & Market Intelligence (`is_live_data` badged).
- **Adopts Project Plan Operational Realism:**
  - **Copilot HITL Mode:** Human staff reviews/approves every draft reply (ODP-005 Option B).
  - **Read-Only Transaction Lookup Tool:** Supports `03_mock_transactions.csv` (`TCK-1001..1004, 1011`) (ODP-004 Option B).
  - **Structured Market Data in PostgreSQL:** Member 4 delivers `05_demo_market_data.csv` + optional limited scraper into SQL/Dashboard (ODP-002 Option B).
  - **Orchestrated Roster:** LLM for Router & RAG Synthesis; Deterministic/API tools for Calculator, Transaction, Market; Rule-based Escalation (ODP-003 Option B).
- **Explicitly Deferred to Post-MVP (Documented PRD Deviations):**
  - Self-service API key management UI & external embeddable JS chat widget scripts.
  - Automated Live Scraper → Vector DB continuous sync.
  - Reducing-balance interest accruals & early repayment penalty formulas (pending business rules).
  - Live external Zendesk/Intercom webhooks.
- **Risk Assessment:** 🟢 **Achievable** within the 16-day sprint (28 Nov – 13 Dec) while preserving security, grounding, and all core demo/evaluation tests.

---

## Option 3: Minimal Demo-Only Baseline (Strict Project Plan Only)
- **Includes:** Single-tenant demo, `pgvector` semantic search, basic agent routing, `05_demo_market_data.csv` on Streamlit/React Dashboard, no `tenant_id`.
- **Risk Assessment:** 🟡 **Low schedule risk, High architectural debt** — diverges significantly from PRD Multi-Tenancy and Hybrid RAG requirements; requires DB/Vector rewrite for production SaaS.

---

> **User Action Required:** Please confirm whether **Option 2** (or a modified combination of ODP-001..006) is approved as the official MVP baseline.
