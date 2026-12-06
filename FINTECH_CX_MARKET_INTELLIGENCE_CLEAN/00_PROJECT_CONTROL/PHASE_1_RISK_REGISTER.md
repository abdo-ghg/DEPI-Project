# Phase 1 Risk Register

> **Updated:** 2026-11-29

| ID | Risk | Severity | Mitigation |
|---|---|---|---|
| **R1** | **No LLM API Keys in Environment** | 🔴 High | Implement `LLMProvider` abstraction with deterministic offline provider for reproducible demo/testing; Gemini/OpenAI adapters plug in immediately once keys are supplied. |
| **R2** | **7-Day Committee Deadline (Dec 6)** | 🔴 High | Freeze scope to MVP Option 2; use SQLite + Streamlit provisional stack; reserve Dec 5 strictly for rehearsal & critical fixes. |
| **R3** | **Offline Vector Embeddings Blocked** | 🟡 Medium | ChromaDB default ONNX model requires internet download. Use `sklearn` sparse + pluggable dense adapter offline until local/API embeddings are configured. |
| **R4** | **Missing `contracts` Data for `TCK-1004`** | 🟡 Medium | Without separate authorization to create `07_mock_contracts_demo.csv`, `TCK-1004` gracefully routes to `ask_for_details` / human review per `ODP-004` Option B2 fallback. |
| **R5** | **Member 4 Live Scraper Fragility** | 🟢 Low | `05_demo_market_data.csv` is used as clearly labeled Demo Data (`is_live_data=false`) per Project Plan Sec 10. |
