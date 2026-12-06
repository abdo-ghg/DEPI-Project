# Technical Stack Benchmark Report (Phase 0.7)

> **Phase:** 0.7 – Technical Stack Evaluation  
> **Date:** 2026-11-29  
> **Status:** `BENCHMARK PARTIALLY EXECUTED — BLOCKED ON MISSING API KEYS & DB PACKAGES`  
> **Rule:** All technology selections remain **`PENDING EXPLICIT USER APPROVAL`**. No numbers are fabricated or extrapolated.

---

## 1. Environment Availability Audit (Verified 2026-11-29)

| Component | Status in Current Environment | Impact on Empirical Benchmarking |
|---|---|---|
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | `NOT_SET` | Live Gemini API benchmark **could not be executed**. |
| `OPENAI_API_KEY` | `NOT_SET` | Live OpenAI API benchmark **could not be executed**. |
| `chromadb` | `INSTALLED` | Initialized offline, but `.add()` failed with `ConnectError: [Errno 11001] getaddrinfo failed` (default ONNX embedding model requires internet download). |
| `sklearn` (`TfidfVectorizer`) | `INSTALLED` | **Executed offline** on `01_sample_company_policy.md`. |
| `pgvector`, `psycopg2`, `qdrant_client`, `faiss`, `rank_bm25` | `NOT_INSTALLED` | Live `pgvector` / `Qdrant` / `FAISS` / `BM25` benchmarks **could not be executed**. |

---

## 2. Executed Empirical Benchmark: Offline Sparse Retrieval on `01_sample_company_policy.md`

### Methodology
- **Script:** Scratch benchmark (`scratch/vector_benchmark.py` — no production code created in workspace).
- **Corpus:** `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` split by `## ` headers into **6 section chunks** (`## 1.` through `## 6.`).
- **Retriever:** `TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))` + cosine similarity (lexical/sparse proxy).
- **Test Queries (5):** `EVAL-01`, `EVAL-02`, `EVAL-07` from `06_model_evaluation_tests.json`, plus 2 Arabic policy queries from Policy Section 6.

### Observed Results
| Query ID | Language | Expected Section | Top-1 Retrieved Section | Score | Hit? |
|---|---|---|---|---|---|
| `EVAL-01` | EN | `## 1. تحديث حالة الدفع` | `## 1. تحديث حالة الدفع` | `0.175` | ✅ `True` |
| `EVAL-02` | AR | `## 3. السداد المبكر والاسترداد` | `## 6. أمثلة أسئلة يمكن اختبارها` | `0.368` | ❌ `False` |
| `EVAL-07` | EN | `## 3. السداد المبكر والاسترداد` | `## 1. تحديث حالة الدفع` | `0.092` | ❌ `False` |
| `Q-AR-1` | AR | `## 1. تحديث حالة الدفع` | `## 6. أمثلة أسئلة يمكن اختبارها` | `0.579` | ❌ `False` |
| `Q-AR-2` | AR | `## 4. الشكاوى والتصعيد` | `## 6. أمثلة أسئلة يمكن اختبارها` | `0.384` | ❌ `False` |

- **Observed Sparse Top-1 Recall:** **`1 / 5` (`20%`)**
- **Observed Total Runtime:** **`16.94 ms`**

### Key Empirical Findings from Executed Test
1. **Cross-Lingual Failure (`EVAL-07`):** Sparse/lexical retrieval alone **cannot** map English queries (*"early repayment penalty"*) to Arabic policy text (*"السداد المبكر"*). **Multilingual dense embeddings are mandatory** for bilingual RAG.
2. **FAQ / Sample-Question Section Distraction:** Section 6 (`## 6. أمثلة أسئلة يمكن اختبارها`) echoed the exact wording of `EVAL-02`, `Q-AR-1`, and `Q-AR-2`, outranking the actual rule sections (`## 1.`, `## 3.`, `## 4.`). **Actionable RAG Design Finding:** Chunking/indexing must either exclude non-authoritative sample-question lists or retrieve `top_k >= 3` with hybrid dense + sparse reranking.
3. **Offline Vector Model Requirement:** ChromaDB's default embedding model requires internet download on first run (`ConnectError`). Any local/Docker deployment must pre-bundle an offline multilingual embedding model or use an API embedding endpoint.

---

## 3. Blocked / Pending Benchmarks (Reproducible Protocol for Team Execution)

| Benchmark | Blocker | Required Action to Execute |
|---|---|---|
| **LLM Provider (`Gemini` vs. `OpenAI`)** | `GEMINI_API_KEY` and `OPENAI_API_KEY` not set; no network in sandbox | Provide API keys in team `.env`, run `02_support_tickets_test.json` (12 tickets) + `06_model_evaluation_tests.json` (`EVAL-01..08`), and record: intent/sentiment accuracy, JSON schema validity, Arabic dialect handling, prompt-injection refusal, P95 latency, and cost/ticket. |
| **Vector DB (`pgvector` vs. `Qdrant/ChromaDB`)** | `pgvector`, `psycopg2`, `qdrant_client`, `rank_bm25` not installed; no local Postgres instance | Provision Docker Compose (`postgres+pgvector` and `qdrant` or `chromadb`), index `01_sample_company_policy` with multilingual embeddings + BM25/FTS, measure Top-3 recall on bilingual queries and cross-tenant isolation (`TEN-A` vs `TEN-B`). |

---

## 4. Trade-Offs & Non-Final Recommendations (`PENDING USER APPROVAL`)

- **RAG Architecture:** The offline benchmark proves **Hybrid (`BM25/FTS + multilingual dense`)** is required (sparse-only fails cross-lingual queries).
- **Vector DB Recommendation (Non-Final):**
  - If team prioritizes **single-DB operational simplicity** for the 16-day window: **`PostgreSQL + pgvector` + `tsvector`/BM25** (managed by Member 2 alongside relational tables, enforcing `tenant_id` in SQL/RLS).
  - If team prioritizes **native per-tenant collection isolation** per PRD Sec 4: **`Qdrant` or `ChromaDB`**.
- **LLM Provider:** Cannot recommend Gemini vs. OpenAI empirically until API keys are provided and `EVAL-01..08` / `TCK-1001..1012` are benchmarked.
- **Frontend (`React/Next.js` vs. `Streamlit`):** Remains `PENDING` Member 3's confirmed capacity assessment.
