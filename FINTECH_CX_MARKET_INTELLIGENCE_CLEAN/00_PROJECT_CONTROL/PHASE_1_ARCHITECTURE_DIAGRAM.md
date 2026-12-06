# PHASE 1 — System Architecture & Member 4 Integration Diagram

**Project:** FinTech CX & Market Intelligence SaaS MVP  
**Date:** 2026-11-29  
**Status:** Phase 1 MVP (Synthetic Data Demo — Not Production)

---

## 1. End-to-End Hybrid AI & Security Architecture

```mermaid
flowchart TD
    UI["Streamlit UI (7 Tabs)<br/>Customer Chat | KB Upload | Tickets | Copilot Queue | Dashboard | Market | TX Lookup"]
    API["FastAPI Backend (src/api/app.py)<br/>Bearer Token Auth -> Trusted tenant_id & customer_id (ODP-001)"]

    UI -->|HTTPS/HTTP + Bearer Token| API

    subgraph Security_Gate["Deterministic Security & Pre-Screening (Outside LLM)"]
        AUTH["resolve_auth_context()<br/>TRUSTED_TOKENS Registry"]
        INJ["detect_prompt_injection()<br/>Regex Pre-Screen before LLM"]
    end

    API --> AUTH --> INJ

    INJ -->|Blocked| ESC_GATE["PROMPT_INJECTION_BLOCKED<br/>workflow_state = ESCALATED"]
    INJ -->|Clean| ROUTER

    subgraph AI_Orchestrator["Hybrid Orchestrator (src/agents/orchestrator.py)"]
        ROUTER["LLMProvider.classify()<br/>Primary: GeminiProvider (gemini-1.5-flash)<br/>Fallback: OfflineDeterministicProvider"]
        RAG["TenantRAGStore (src/rag/indexer.py)<br/>Sparse TF-IDF + Bilingual Synonyms<br/>Scoped by tenant_id"]
        CALC["Deterministic Calculator (src/tools/calculator.py)<br/>Decimal ROUND_HALF_UP (ODP-006)"]
        TX_TOOL["Authorized TX Lookup<br/>verify_transaction_ownership() (ODP-004)"]
        MKT_TOOL["Market Data Read Tool<br/>Tenant-scoped SQLite/PostgreSQL"]
        SYNTH["LLMProvider.synthesize_reply()<br/>Grounded in verified_facts only"]
    end

    ROUTER --> RAG
    ROUTER --> CALC
    ROUTER --> TX_TOOL
    ROUTER --> MKT_TOOL

    RAG --> SYNTH
    CALC --> SYNTH
    TX_TOOL --> SYNTH
    MKT_TOOL --> SYNTH

    subgraph Terminal_Gate["Response Handler & HITL Copilot Gate"]
        PROV["_response_handler()<br/>Typed Provenance Gate (ODP-003)<br/>block_auto_reply = True (ODP-005)"]
        QUEUE["Copilot Review Queue<br/>Approve / Edit & Approve / Escalate / Reject"]
        CHAT_VIS["_customer_visible_message()<br/>Approved -> Final Reply<br/>Pending/Rejected/Escalated -> Safe Placeholder"]
    end

    SYNTH --> PROV --> QUEUE --> CHAT_VIS
    ESC_GATE --> PROV
    CHAT_VIS --> UI
```

---

## 2. Gemini Provider Fallback & Provenance Flow

```mermaid
sequenceDiagram
    participant C as Customer (AR/EN)
    participant API as FastAPI (/api/chat/messages)
    participant Orch as Orchestrator
    participant Gem as GeminiProvider
    participant Off as OfflineDeterministicProvider
    participant Gate as ResponseHandler (ODP-003/005)
    participant Staff as Staff Copilot Queue

    C->>API: POST /api/chat/messages (Bearer Token)
    API->>Orch: analyze_ticket(auth, ticket_id, message)
    Orch->>Orch: detect_prompt_injection()
    alt GEMINI_API_KEY configured
        Orch->>Gem: classify(message)
        alt Gemini Success
            Gem-->>Orch: {language, category, sentiment, priority}
        else GeminiAPIError / Timeout / Quota
            Orch->>Off: classify(message) [ai_provider_mode="offline_fallback"]
        end
    else No API Key
        Orch->>Off: classify(message) [ai_provider_mode="offline_deterministic"]
    end
    Orch->>Orch: Execute Authorized Tools (RAG, TX, Calculator, Market)
    Orch->>Gem: synthesize_reply(verified_facts, policy_refs, calc_result)
    Orch->>Gate: Validate typed provenance + enforce block_auto_reply=True
    Gate-->>API: Draft queued (AWAITING_HUMAN_REVIEW / ESCALATED)
    API-->>C: Safe placeholder ("Pending Human Approval")
    Staff->>API: POST /api/responses/{id}/review (approve / edit_and_approve)
    C->>API: GET /api/chat/conversations/{id}
    API-->>C: Approved response visible in conversation
```

---

## 3. Member 4 Coordination — Market Data Schema & API Contract

> **Ownership Boundary:** Member 4 owns the external scraper implementation and market data preparation (`05_demo_market_data.csv` / live feed). Member 1 owns AI-side retrieval (`market_inquiry` tool in `src/agents/orchestrator.py`) and read integration (`GET /api/market-data`).

### 3.1 Required Database / Ingestion Schema (`MarketData`)

| Field | Type | Required | Description |
|---|---|---|---|
| `tenant_id` | `str` | Yes | Target tenant scope (default `TEN-DEMO-01` for demo) |
| `source_name` | `str` | Yes | Competitor or market source name (e.g. `Demo Competitor A`) |
| `product` | `str` | Yes | Product name (e.g. `Installment Plan 6M`) |
| `rate_percent` | `float` | Yes | Annual/flat interest rate percentage |
| `fee_egp` | `float` | Yes | Upfront/admin fee in EGP |
| `captured_at` | `str` (ISO date) | Yes | Timestamp/date of capture (`YYYY-MM-DD` or ISO-8601) |
| `source_url` | `str` | Yes | Verifiable URL of source page (required by ODP-003 provenance) |
| `is_live_data` | `bool` | Yes | `false` for synthetic/demo data, `true` only for verified live scrape |

### 3.2 API & Provenance Contract

- **Read Endpoint (Implemented):** `GET /api/market-data`
  - Returns `{ "records": [...], "contains_demo_data": bool, "last_captured_at": str | null }`
- **AI Tool Provenance Requirement (ODP-003):**
  - `_response_handler()` rejects any `market` fact missing `captured_at`, `source_url` (non-null), or `is_live_data` boolean.
- **Handoff Format for Member 4:**
  - Member 4 may deliver either a UTF-8 CSV matching `04_TEST_DATA/05_demo_market_data.csv` columns (`source_name,product,rate_percent,fee_egp,captured_at,source_url,is_live_data`) or a JSON batch matching the schema above.
