# Technical Stack Comparison (Evidence-Based — No Selection Made)

> **Status:** `PHASE 0.6 – REFINED DECISION PACKAGE – PENDING USER APPROVAL`  
> **Date:** 2026-11-28  
> **Rule:** This document compares options cited in the PRD, Project Plan, and FinPilot Reference. **No technology is selected here without team input and user approval.**

---

## 1. LLM Providers

| Criterion | Gemini API *(Cited in FinPilot Sec 10)* | OpenAI API *(Cited in FinPilot Sec 10)* |
|---|---|---|
| **Source Basis** | FinPilot Sec 10 (*"Gemini أو OpenAI API بعد تقييم الجودة والتكلفة والخصوصية"*); PRD does not name a specific LLM provider. | FinPilot Sec 10; PRD does not name a specific LLM provider. |
| **Arabic (MSA + Egyptian Dialect) & English** | Strong multilingual support; requires empirical evaluation on `TCK-1001..1012` (especially Egyptian dialect in `TCK-1002, 1004, 1006, 1008, 1010, 1012`). | Strong multilingual support; requires empirical evaluation on `TCK-1001..1012`. |
| **Structured JSON Output** | Supports structured JSON schema outputs (needed for Response Handler). | Supports structured JSON schema outputs (needed for Response Handler). |
| **PRD Sec 5 Privacy (`Zero model training`)** | Requires paid/enterprise API tier terms confirming zero training on tenant data (free tiers may log/train). | Standard API terms state zero training on API data by default; enterprise/DPA options available. |
| **Team Input Needed** | Available API keys/credits, budget/quota limits, and latency benchmark on `06_model_evaluation_tests.json`. | Available API keys/credits, budget/quota limits, and latency benchmark on `06_model_evaluation_tests.json`. |

---

## 2. Vector Storage & Hybrid Search (RAG)

| Criterion | Dedicated Vector DB (`ChromaDB / FAISS / Qdrant`) *(PRD Pillar 2 & Sec 4)* | `PostgreSQL + pgvector` *(Project Plan Sec 9 & FinPilot Sec 8)* |
|---|---|---|
| **Source Basis** | PRD Pillar 2 & Sec 4 explicitly list `ChromaDB / FAISS / Qdrant` with isolated collections per tenant and Hybrid Search (`BM25 + dense`). | Project Plan Sec 9 (*"PostgreSQL، ويمكن استخدام pgvector للبحث المتجهي إذا كان مناسبًا للفريق"*) & FinPilot Sec 8. |
| **Multi-Tenant Isolation (ODP-001)** | **ChromaDB / Qdrant:** Native per-tenant collections/namespaces.<br>**FAISS:** Requires separate per-tenant index files or custom ID-filtering wrapper. | Native `tenant_id` column + SQL `WHERE tenant_id = ...` / Row-Level Security in the same DB as relational tables. |
| **Hybrid Search (`BM25 + Dense`)** | Requires pairing with a BM25 library (e.g., `rank_bm25`) or Qdrant sparse+dense vectors. | `pgvector` handles dense vectors; PostgreSQL native Full-Text Search (`tsvector` / `GIN`) or Python `rank_bm25` handles sparse/keyword search. |
| **Operational Complexity (16-Day Sprint)** | Extra service/storage to manage alongside PostgreSQL (except in-process Chroma/FAISS, which complicates multi-worker concurrency). | **Single database** (PostgreSQL) managed by Member 2; fewer moving parts for Docker/deployment. |
| **Team Input Needed** | Member 1 & Member 2 preference: single-DB simplicity (`pgvector` + FTS/BM25) vs. PRD-listed dedicated Vector DB (`Qdrant`/`ChromaDB`). |

---

## 3. Frontend Frameworks

| Criterion | `React.js / Next.js` (+ TailwindCSS) *(PRD Sec 4, Project Plan Sec 9, FinPilot Sec 10)* | `Streamlit` *(PRD Sec 4 fallback, Project Plan Sec 9 fallback)* |
|---|---|---|
| **Source Basis** | Primary recommendation in PRD Sec 4, Project Plan Sec 9, and FinPilot Sec 10. | Explicitly listed as *"fast MVP"* / *"إذا كان الوقت محدودًا"* fallback in both PRD Sec 4 and Project Plan Sec 9. |
| **UI Capabilities** | Full control over Copilot Review Queue, custom auth/tenant flows, rich Plotly/Chart.js dashboards, and future embeddable chat widget. | Rapid Python-only prototyping for Policy Upload, Ticket Test, and Plotly Dashboard; limited custom layout/auth/widget support. |
| **Integration with FastAPI** | Clean decoupled REST/JSON consumption (Member 3 works independently against OpenAPI spec). | Consumes FastAPI over HTTP (`requests`/`httpx`) or runs in Python; state management on complex multi-tab review queues can be brittle. |
| **16-Day Schedule Fit** | Best if Member 3 is already fluent in React/Next.js. | Best if Member 3 prefers Python and time is constrained before Dec 11 feature freeze. |
| **Team Input Needed** | Member 3's actual proficiency and readiness with React/Next.js vs. Streamlit. |

---

> **Approval Status:** `PENDING` — Requires team input (Members 1–4) and explicit user selection before finalizing the architecture baseline.
