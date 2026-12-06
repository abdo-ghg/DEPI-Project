# Technical Stack Comparison (Preliminary Qualitative Assessment — PENDING)

> **Status:** `PHASE 0.6 – FINAL REVIEW PACKAGE – PENDING EXPLICIT USER APPROVAL`  
> **Date:** 2026-11-29  
> **Important Notice:** This document is a **preliminary qualitative assessment**, **NOT an empirical benchmark**. **All technology selections remain `PENDING`** until required team inputs and practical benchmark tests are completed.  
> **Previous Version Preserved At:** `07_ARCHIVE/phase_0_6_pre_final_refinement/TECHNICAL_STACK_COMPARISON.md`

### Revision History
| Version | Date | Summary |
|---|---|---|
| v1.0 | 2026-11-28 | Initial comparison of PRD vs. Project Plan vs. FinPilot stack options |
| v1.1 | 2026-11-29 | Labeled as preliminary qualitative assessment; added required team inputs and empirical benchmark tests |

---

## 1. LLM Providers

| Criterion | Gemini API *(FinPilot Sec 10)* | OpenAI API *(FinPilot Sec 10)* |
|---|---|---|
| **Source Basis** | FinPilot Sec 10; PRD does not name a specific LLM provider. | FinPilot Sec 10; PRD does not name a specific LLM provider. |
| **Qualitative Notes** | Multilingual support; structured JSON mode; requires paid/enterprise API terms to guarantee PRD Sec 5 *"zero model training"*. | Multilingual support; structured JSON mode; standard API terms exclude training by default. |
| **Selection Status** | **`PENDING`** | **`PENDING`** |

### Required Team Input & Practical Tests Before Selection
- **Team Input:** Confirm available API keys, billing/quota limits, and compliance with PRD Sec 5 (*zero model training on tenant data*).
- **Empirical Benchmark Needed (by Member 1):** Run both candidates (if keys available) against `02_support_tickets_test.json` (12 AR/EN tickets, especially Egyptian dialect) and `06_model_evaluation_tests.json` (`EVAL-01..08`) measuring:
  1. Intent & sentiment classification accuracy (`*_expected`).
  2. Strict JSON schema compliance rate.
  3. Arabic/English citation grounding & prompt-injection refusal (`EVAL-06`, `TCK-1009`).
  4. P95 latency and cost per ticket.

---

## 2. Vector Storage & Hybrid Search (RAG)

| Criterion | Dedicated Vector DB (`ChromaDB / FAISS / Qdrant`) *(PRD Pillar 2 & Sec 4)* | `PostgreSQL + pgvector` *(Project Plan Sec 9 & FinPilot Sec 8)* |
|---|---|---|
| **Source Basis** | PRD Pillar 2 & Sec 4 specify `ChromaDB / FAISS / Qdrant` with isolated collections per tenant and Hybrid Search (`BM25 + dense`). | Project Plan Sec 9 & FinPilot Sec 8 propose `PostgreSQL + pgvector` for MVP simplicity. |
| **Qualitative Notes** | **Qdrant/ChromaDB** offer native per-tenant collections (stronger isolation than metadata filtering alone); **FAISS** requires per-tenant index management; all require pairing with BM25 (e.g., `rank_bm25` or Qdrant sparse vectors). | Single database alongside relational tables; supports `tenant_id` SQL filtering/RLS + PostgreSQL `tsvector` or Python `rank_bm25` for hybrid search. |
| **Selection Status** | **`PENDING`** | **`PENDING`** |

### Required Team Input & Practical Tests Before Selection
- **Team Input (Members 1 & 2):** Confirm deployment target (local Docker vs. managed DB) and whether Member 2 can provision `pgvector` extension cleanly or prefers a dedicated container (e.g., Qdrant).
- **Empirical Benchmark Needed (by Member 1):** Test Hybrid (`BM25 + dense`) vs. dense-only retrieval on `01_sample_company_policy` against `EVAL-01`, `EVAL-02`, `EVAL-07` and cross-tenant isolation negative tests.

---

## 3. Frontend Frameworks

| Criterion | `React.js / Next.js` (+ TailwindCSS) *(PRD Sec 4, Project Plan Sec 9)* | `Streamlit` *(PRD Sec 4 & Project Plan Sec 9 fallback)* |
|---|---|---|
| **Source Basis** | Primary recommendation in PRD, Project Plan, and FinPilot. | Explicitly listed as fast-MVP fallback in both PRD and Project Plan. |
| **Qualitative Notes** | Full control over Copilot Review Queue, tenant auth flows, custom charts, and future widget UI. | Fast Python-only prototyping for Policy Upload, Ticket Test, and Plotly Dashboard; limited custom auth/layout control. |
| **Selection Status** | **`PENDING`** | **`PENDING`** |

### Required Team Input & Practical Tests Before Selection
- **Team Input (Member 3):** Confirm Member 3's proficiency and realistic delivery capacity in React/Next.js vs. Streamlit before the Dec 11 feature freeze.
- **Practical Check:** Verify Member 3 can consume Member 2's FastAPI OpenAPI endpoints (auth header, file upload, review actions, dashboard metrics) cleanly in the chosen framework.
