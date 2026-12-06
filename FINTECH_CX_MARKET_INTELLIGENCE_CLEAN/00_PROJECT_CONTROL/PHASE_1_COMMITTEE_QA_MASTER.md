# PHASE 1 — Committee Q&A Master (32 Questions)

**Project:** FinTech CX & Market Intelligence SaaS (MVP)  
**Date:** 2026-11-29 (Day 7)

---

## Business (4 Questions)

**Q1. What problem are we solving?**  
FinTech support teams in Egypt/MENA handle high volumes of bilingual (Arabic/English) payment, installment, and policy inquiries where a single wrong fee or balance promise creates regulatory and financial risk, while teams simultaneously lack structured competitor rate visibility.

**Q2. Who pays for the product?**  
B2B FinTech lenders, BNPL providers, digital wallets, and consumer-finance companies on a multi-tenant SaaS subscription model.

**Q3. Why would a FinTech company adopt it?**  
It reduces agent drafting time by retrieving exact policy sections and transaction facts in AR/EN while preserving compliance through mandatory human approval (`block_auto_reply=True`) and deterministic math.

**Q4. What differentiates it from a conventional chatbot?**  
Conventional chatbots auto-send unverified LLM text and hallucinate numbers. Our MVP enforces server-side tenant/customer ownership (`ODP-004`), deterministic `Decimal` math (`ODP-006`), typed provenance validation (`ODP-003`), and mandatory Copilot human approval (`ODP-005`).

---

## AI & RAG (5 Questions)

**Q5. Why RAG instead of fine-tuning?**  
Lending policies, fee schedules, and installment rules change frequently and differ per tenant. RAG lets each tenant upload updated `.md`/`.docx`/`.pdf` policies immediately with source citations and zero retraining.

**Q6. How do we reduce hallucinations?**  
Four layers: (1) deterministic pre-screening, (2) grounded prompting restricted to `verified_facts` and `policy_references`, (3) zero LLM arithmetic (Python `Decimal`), and (4) `_response_handler()` typed provenance gate + human review before delivery.

**Q7. How is retrieved evidence validated?**  
`_response_handler()` checks that every `policy` fact has `source_id` and `section_ref`, every `transaction` fact has `source_id` and `captured_at`, every `calculation` fact comes from `deterministic_calculator`, and every `market` fact has `captured_at`, non-null `source_url`, and `is_live_data`. Missing provenance triggers `VALIDATION_FAILED`.

**Q8. Why sparse retrieval currently?**  
ChromaDB's default ONNX dense embedder requires downloading model weights from the internet, which fails in offline/sandbox environments. We used `scikit-learn` TF-IDF with Arabic/English synonym expansion (`TenantRAGStore`) so retrieval is 100% reproducible offline, and disclose that dense semantic search is a Phase 2 upgrade.

**Q9. What are the limitations of the evaluation sample?**  
Our evaluation uses **12 synthetic tickets**, **8 behavioral cases**, and **6 Day 4 Gemini+RAG cases** on a single synthetic policy document (`01_sample_company_policy.md`). It proves deterministic control behavior and basic AR/EN synthesis, **not** production-scale statistical accuracy.

---

## Agents & Orchestration (4 Questions)

**Q10. Why custom orchestration instead of LangGraph?**  
For a 1-turn regulated workflow with strict deterministic gates, a typed Python pipeline (`analyze_ticket()` in `src/agents/orchestrator.py`) is simpler to audit, debug, and test without framework overhead. LangGraph is **not** in the MVP runtime and is only a potential Phase 2 option if complex multi-step agent loops are needed.

**Q11. Which tasks use LLMs?**  
Only two tasks: `LLMProvider.classify()` (language, intent, sentiment, priority) and `LLMProvider.synthesize_reply()` (drafting natural AR/EN text from `verified_facts`).

**Q12. Which tasks are deterministic?**  
Authentication (`resolve_auth_context`), prompt-injection pre-screening (`detect_prompt_injection`), transaction ownership (`verify_transaction_ownership`), financial math (`calculate`), rule-based escalation, provenance validation (`_response_handler`), and HITL gating (`_customer_visible_message`).

**Q13. How are tool calls authorized?**  
The LLM **never** invokes tools directly or passes `tenant_id`/`customer_id`. Python orchestrator code executes tools using server-resolved `AuthContext` from the Bearer token.

---

## Financial Safety (4 Questions)

**Q14. How are calculations performed?**  
Deterministically in `src/tools/calculator.py` (`calculate()`) supporting `installment_multiplication` and `simple_flat_rate`. Unsupported types (e.g., `early_repayment_penalty`, reducing balance, daily accrual) are refused with `UNSUPPORTED_OR_UNCONFIGURED_FORMULA`.

**Q15. Why Python `Decimal`?**  
Binary floating-point (`float`) introduces representation errors in currency arithmetic. `Decimal` with `ROUND_HALF_UP` to `0.01 EGP` ensures exact, auditable financial totals.

**Q16. What financial assumptions does the calculator make?**  
`simple_flat_rate` uses `principal + principal * (rate/100) * (months/12)` and explicitly discloses in `assumptions[]` that the indicative monthly installment is not a reconciled amortization schedule, reporting any `rounding_difference_egp` (`ODP-006`).

**Q17. How do we prevent unauthorized transaction disclosure?**  
`verify_transaction_ownership()` checks `record_tenant_id == auth.tenant_id` and (for customers) `record_customer_id == auth.customer_id`, raising `HTTP 403` before any transaction fact enters `verified_facts` or the LLM prompt.

---

## Security (4 Questions)

**Q18. How is tenant isolation enforced?**  
`tenant_id` is resolved server-side from `TRUSTED_TOKENS` and applied as a mandatory filter in `TenantRAGStore`, SQLAlchemy queries (`Transaction`, `MarketData`, `Ticket`, `AIResponse`, `ChatConversation`, `ChatMessage`), and dashboard aggregations.

**Q19. Can a customer manipulate `tenant_id`?**  
No. `TicketCreateRequest` and `ChatMessageRequest` do not define `tenant_id` or `customer_id` fields; all authorization derives strictly from the `Authorization: Bearer <token>` header.

**Q20. How are prompt injection attempts handled?**  
`detect_prompt_injection()` runs before any LLM call using deterministic EN/AR regex patterns. Flagged messages bypass the LLM, receive `PROMPT_INJECTION_BLOCKED`, and transition to `ESCALATED` (`ai_provider_mode="deterministic_security_gate"`).

**Q21. Why is human approval mandatory?**  
In regulated FinTech CX, an unverified AI promise (e.g., confirming a `Pending` payment or inventing an early-repayment fee) creates legal liability. `block_auto_reply=True` guarantees a human staff member reviews, edits, or rejects every draft (`ODP-005`).

---

## Reliability (4 Questions)

**Q22. What happens when Gemini returns `HTTP 429`?**  
`GeminiProvider._generate_text()` raises `GeminiAPIError` immediately (no retry/backoff in MVP — `DEF-002`). `analyze_ticket()` catches it, switches to `OfflineDeterministicProvider`, and sets `ai_provider_mode="offline_fallback"` plus `ai_fallback_reason`.

**Q23. What does Offline Fallback actually do?**  
It classifies AR/EN intent/sentiment via deterministic rules and builds a grounded template reply (`_build_grounded_draft`) from `verified_facts`, `calculation_result`, and `missing_info`—preserving provenance and HITL without network access.

**Q24. What happens when evidence is missing?**  
Missing policy/transaction/schedule data is appended to `missing_info`, flagged (e.g., `POLICY_GAP_EARLY_REPAYMENT_FEE`), and escalated (`installment_inquiry` -> `ESCALATED`) rather than guessed.

**Q25. What is not production-ready?**  
SQLite single-file DB, static `TRUSTED_TOKENS` map, no TLS, no retry/backoff on Gemini `HTTP 429`, sparse-only RAG, synthetic datasets, read-access audit logging gap (`DEF-003`), and unexecuted Chrome interactive UI walkthrough (`DEF-001` pending Dec 5).

---

## Evaluation (4 Questions)

**Q26. What was tested?**  
16 automated `pytest` unit/integration tests (calculator, mocked Gemini & fallback, chat HITL/isolation, E2E API, security), 25 structured offline evaluation checks (`run_evaluation.py`), and 10 Day 4 live Gemini/E2E runs (`verify_day4_e2e.py`).

**Q27. What do the metrics prove?**  
They prove that on our synthetic test suite, deterministic security gates, tenant isolation, `Decimal` math, provenance validation, HITL blocking, and Gemini-to-offline fallback work as specified.

**Q28. What do they NOT prove?**  
They do **not** prove generalization to real messy customer dialects, large multi-document enterprise KBs, high-concurrency PostgreSQL load, or interactive Chrome browser rendering (pending Dec 5 rehearsal).

**Q29. How would we evaluate the system with real enterprise data?**  
Partner with a pilot FinTech using anonymized/sanitized historical tickets, expand to hundreds of labeled AR/EN cases, benchmark dense vs. sparse RAG Recall@K, measure human edit distance in the Copilot Queue, and run red-team penetration testing.

---

## Market Intelligence (3 Questions)

**Q30. Is market data live or synthetic?**  
Strictly **synthetic demo data** (`04_TEST_DATA/05_demo_market_data.csv`, `is_live_data=false`), explicitly labeled in both the API (`/api/market-data` `contains_demo_data: true`) and Tab 6 UI warning banner.

**Q31. Who owns the scraper?**  
**Member 4** owns market data collection, web scraping, and market analytics data preparation. Member 1 owns only AI-side retrieval and read integration.

**Q32. How are source timestamps and provenance represented?**  
Each `MarketData` record stores `captured_at`, `source_url`, and `is_live_data`; `_response_handler()` rejects any `market` fact missing those fields (`PROVENANCE_VALIDATION_FAILED:market`).
