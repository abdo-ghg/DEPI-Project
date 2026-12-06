# PHASE 1 — Final Demo Stability Check: RAG Re-Indexing & Tenant Safety

**Project:** FinTech CX & Market Intelligence SaaS (MVP)  
**Inspection Mode:** Strictly READ-ONLY (`src/`, `run.py`, `tests/`, and frozen `.pptx` unmodified)  
**Date:** 2026-11-29

---

## 1. Files & Functions Inspected

| File | Functions / Symbols Inspected | Purpose |
|---|---|---|
| `src/frontend/app.py` | Sidebar actor selector (lines 25–30), Tab 2 upload UI (lines 161–180) | Sends multipart `POST /api/documents` with Bearer token |
| `src/api/app.py` | `bootstrap_db()` (31–37), `ingest_document_bytes()` (75–136), `upload_document()` (139–153) | Auth resolution, `DOC-*` ID generation, file save, `rag_store` indexing, DB persistence |
| `src/security/auth.py` | `AuthContext`, `resolve_auth_context()` (19–38) | Server-side Bearer token resolution via `TRUSTED_TOKENS` |
| `src/config.py` | `TRUSTED_TOKENS` (19–38) | Static demo token registry |
| `src/rag/indexer.py` | `chunk_policy_text()` (56–88), `TenantRAGStore` (`__init__`, `index_document`, `search`, lines 91–150), `rag_store` | In-memory per-tenant TF-IDF indexing and retrieval |
| `src/agents/orchestrator.py` | `analyze_ticket()` RAG node (217–242), `_response_handler()` (415–416) | `top_k=2` search, provenance attachment, and validation gate |

---

## 2. Verified Behavior vs. Assumptions

| # | Check | Verified Behavior (Observed in Code) |
|---|---|---|
| **1** | **Tab 2 Upload Flow** | Streamlit Tab 2 (`src/frontend/app.py:161-180`) posts the uploaded file + `doc_type` to `POST /api/documents` using `headers={"Authorization": f"Bearer {token}"}` from the sidebar `Active Demo Actor`. |
| **2** | **Trusted Identity & Tenant Context** | `resolve_auth_context()` (`src/security/auth.py:19-38`) maps `token-staff-ten-demo-01` to `AuthContext(user_id="USR-STAFF-01", tenant_id="TEN-DEMO-01", role="staff", customer_id=None)`. Client forms cannot supply `tenant_id`. |
| **3** | **`USR-STAFF-01` Authorization** | **Authorized** to upload for `TEN-DEMO-01`. *(Gap noted below: endpoint lacks an explicit `auth.role != "staff"` check.)* |
| **4** | **`TenantRAGStore` Lifecycle** | Instantiated once at import time as `rag_store = TenantRAGStore()` (`src/rag/indexer.py:150`) with in-memory dicts `_collections`, `_vectorizers`, and `_matrices`. |
| **5** | **Restart Behavior** | **Every application restart creates an empty RAG index.** `bootstrap_db()` (`src/api/app.py:31-37`) seeds `Transaction` and `MarketData` in SQLite, but does **not** reload `KnowledgeDocument` files or `01_sample_company_policy.md` into `rag_store`. |
| **6 & 7** | **Repeated Uploads & Duplicates** | **Duplicate chunks and duplicate DB records WILL occur.** `ingest_document_bytes()` (`src/api/app.py:91`) generates a fresh `DOC-{uuid}` on every upload, inserts a new `KnowledgeDocument` row, and `TenantRAGStore.index_document()` (`src/rag/indexer.py:105`) only deduplicates where `c.doc_id != doc_id`. Uploading `01_sample_company_policy.md` twice produces 10 chunks (2x5 sections), which can cause `top_k=2` retrieval to return two copies of the same section. |
| **8** | **Cross-Tenant Isolation** | `_collections`, `_vectorizers`, and `_matrices` are strictly partitioned by `tenant_id` (`src/rag/indexer.py:107-118`). `search(tenant_id, ...)` cannot access another tenant's chunks (also verified by `test_cross_tenant_rag_isolation` PASS). |
| **9** | **Document & Provenance** | `search()` returns `doc_id`, `tenant_id`, `section_ref`, `snippet`, `score`; `orchestrator.py:228-240` attaches `source_id=h["doc_id"]` and `section_ref=h["section_ref"]`, satisfying `_response_handler()` (`line 415`). |
| **10** | **Exact Upload Requirement** | **Yes — the demo requires exactly ONE upload of `01_sample_company_policy.md` after each `python run.py` restart.** |

---

## 3. Tenant Authorization Findings

- **Tenant Boundary (PASS):** `tenant_id` for `POST /api/documents` is derived strictly from `resolve_auth_context` (`TRUSTED_TOKENS`), never from form fields.
- **Role Check Gap (LOW — Phase 2):** Unlike `list_responses()` and `review_response()` (which enforce `if auth.role != "staff": raise 403`), `upload_document()` / `ingest_document_bytes()` does **not** check `auth.role != "staff"`. In the frozen MVP, a valid customer token (`USR-CUS-001`) could call `POST /api/documents` for `TEN-DEMO-01`. Mitigated during demo by operator discipline (always selecting `USR-STAFF-01` in Tab 2).

---

## 4. Exact Safe Upload Procedure for December 5 (and December 6)

1. Start `python run.py` outside the sandbox.
2. Open `http://localhost:8501` in Chrome.
3. In the left sidebar, select **`Staff — TEN-DEMO-01 (USR-STAFF-01)`**.
4. Open **Tab 2 (`📄 2. Knowledge Base Upload`)**.
5. Select `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` with Document Type `company_policy` and click **Upload & Index Document** **EXACTLY ONCE**.
6. Verify success message shows `indexed_chunks: 5` and `status: INDEXED`.
7. **Do NOT click Upload again** unless `python run.py` is restarted. (If accidentally uploaded twice, restart `python run.py` and upload once.)

---

## 5. Rehearsal Blocking Assessment

- **Does any RAG issue block the December 5 rehearsal?** **NO.** Following the single-upload-per-restart procedure above ensures clean `5`-chunk indexing with zero duplicates and full `TEN-DEMO-01` isolation.
- **Frozen Baseline Status:** Preserved intact (`0` files modified in `src/`, `run.py`, `tests/`, or `.pptx`).
