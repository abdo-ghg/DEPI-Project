# PHASE 1 — Committee Q&A Preparation (December 6, 2026)

### Q1: Is this using real Gemini or a mock?
**Answer:** Both are supported by design. In live mode with `GEMINI_API_KEY` set, `GeminiProvider` calls `gemini-2.5-flash` via REST (`x-goog-api-key` header). In Day 4 verification, live Gemini generated grounded Arabic and English responses (`P2-*`, `P3-1`, `P3-2`). When the key is absent or rate-limited (`HTTP 429`), it transparently falls back to `OfflineDeterministicProvider` and records `ai_provider_mode`. Automated pytest tests mock HTTP calls so CI never depends on paid APIs.

### Q2: What happened when Gemini returned HTTP 429 during testing?
**Answer:** During rapid consecutive calls in `verify_day4_e2e.py`, Gemini's free-tier quota returned `HTTP 429` on `P3-3` through `P3-5`. Instead of failing or hiding the error, `analyze_ticket()` caught `GeminiAPIError`, switched to `OfflineDeterministicProvider`, recorded `ai_provider_mode="offline_fallback"` and `ai_fallback_reason`, and still enforced provenance validation and human approval. For Phase 2, we recommend adding exponential backoff and a paid-tier quota.

### Q3: Why did you use sparse TF-IDF RAG instead of dense vector embeddings?
**Answer:** ChromaDB's default ONNX dense embedder requires downloading weights from the internet, which is blocked in offline/sandbox environments. We implemented `TenantRAGStore` using `scikit-learn` TF-IDF with Arabic/English synonym expansion and strict per-tenant isolation. We explicitly disclose this limitation: TF-IDF can miss semantic paraphrases compared to dense embeddings, which is a clean Phase 2 upgrade.

### Q4: How do you prevent the LLM from hallucinating numbers, fees, or customer data?
**Answer:** Three deterministic layers sit outside the LLM:
1. **Zero LLM Math:** All calculations run in Python `Decimal` (`ROUND_HALF_UP`, 2 decimals) with ODP-006 rounding disclosure; unsupported formulas (like early-repayment penalty %) are refused.
2. **Externalized Ownership (ODP-004):** `tenant_id` and `customer_id` come strictly from the server-side token registry; `verify_transaction_ownership()` raises `403` before data reaches the prompt.
3. **Typed Provenance Gate (ODP-003):** `_response_handler()` verifies every policy, transaction, calculation, and market fact has required provenance fields, or transitions to `VALIDATION_FAILED`.

### Q5: Can an AI response ever be sent directly to a customer?
**Answer:** No (ODP-005). `_response_handler()` sets `block_auto_reply=True` and `requires_human_review=True` unconditionally. In Customer Chat, `_customer_visible_message()` returns a safe pending placeholder until staff explicitly approve (`APPROVED`) in the Copilot Review Queue. Rejected or escalated items never expose the raw AI draft or internal staff notes.

### Q6: How complete is the evaluation and is this production-ready?
**Answer:** It is **not** production-ready; it is a Phase 1 MVP validated on synthetic data. We have 16/16 passing automated unit/integration tests, 25/25 passing evaluation checks on synthetic tickets/behavioral cases, and 4/4 + 6/6 Day 4 E2E & Gemini+RAG runs. Remaining gaps before production include interactive browser sign-off (scheduled Dec 5), PostgreSQL migration, TLS/IdP auth, read-access audit logging (`DEF-003`), and Member 4's live market scraper integration.
