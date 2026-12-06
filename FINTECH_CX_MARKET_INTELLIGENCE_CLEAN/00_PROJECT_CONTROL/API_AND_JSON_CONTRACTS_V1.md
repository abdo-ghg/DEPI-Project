# API & JSON Contracts Specification (v1.0)

> **Phase:** 0.7 – API/JSON Contract Finalization  
> **Date:** 2026-11-29  
> **Status:** `PHASE 0.7 – DRAFTED FOR USER & TEAM SIGN-OFF` (Phase 1 implementation NOT authorized)  
> **Traceability:** Aligned with approved Phase 0.6 decisions `ODP-001`..`ODP-006` and `MVP_SCOPE_OPTIONS.md` (v1.2).

---

## Cross-Cutting Authentication, Tenant Context & Error Standards

### 1. Trusted Context Propagation (`ODP-001`, `ODP-004`)
- **Public/Staff Endpoints (`/api/*`):** Member 2's auth middleware resolves `tenant_id`, `user_id`, `role` (`staff` | `admin` | `customer`), and `auth_customer_id` (if customer) strictly from the verified JWT/session token. Client-supplied `tenant_id` in JSON body or query params is **never** trusted over token claims.
- **Internal Service Endpoints (`/ai/*`, `/internal/*`):** Authenticated via internal service-to-service secret header (`X-Internal-Service-Token`) and carry `X-Request-ID`, `X-Tenant-ID`, and `X-Actor-Customer-ID` (resolved by Backend, never extracted from customer text).

### 2. Standardized Error Payload
All `4xx` / `5xx` responses across Contracts 1–5 return:
```json
{
  "error": {
    "code": "STRING_ERROR_CODE",
    "message": "Human-readable description",
    "request_id": "req_01J...",
    "retryable": false
  }
}
```
Common HTTP status codes: `400` (Validation), `401` (Unauthenticated), `403` (Forbidden / Cross-Tenant or Cross-Customer Attempt), `404` (Not Found), `422` (Schema/Unprocessable), `502`/`504` (Upstream Tool/LLM Failure).

---

## Contract 1: Document Indexing (`POST /ai/rag/index`)

- **Parties:** Member 2 (Backend) → Member 1 (AI/RAG Service)
- **Traceability:** `ODP-001` (Vector isolation), `ODP-002` (Unstructured docs), PRD Pillar 2
- **Request Schema:**
```json
{
  "request_id": "req_01J...",
  "tenant_id": "TEN-DEMO-01",
  "doc_id": "DOC-001",
  "doc_title": "Sample Company Policy v1.0",
  "doc_type": "company_policy | market_doc",
  "source_format": "pdf | docx | md",
  "storage_uri": "local://tenants/TEN-DEMO-01/docs/01_sample_company_policy.pdf",
  "metadata": {
    "captured_at": "2026-11-29T12:00:00Z",
    "source_url": null,
    "is_live_data": true
  }
}
```
- **Response Schema (`200 OK`):**
```json
{
  "request_id": "req_01J...",
  "tenant_id": "TEN-DEMO-01",
  "doc_id": "DOC-001",
  "collection_id": "col_ten_demo_01",
  "indexed_chunks": 6,
  "bm25_indexed": true,
  "status": "INDEXED"
}
```
- **Error States:** `400 UNSUPPORTED_FORMAT`, `403 TENANT_MISMATCH`, `422 EMPTY_OR_CORRUPT_DOCUMENT`, `500 VECTOR_INDEX_FAILURE`.
- **Dependencies:** Member 2 persists file & `Knowledge_Documents` row before calling Member 1; Member 1 indexes into `tenant_id`-isolated collection + BM25 index.

---

## Contract 2: Ticket Analysis & Response Handler (`POST /ai/tickets/analyze`)

- **Parties:** Member 2 (Backend) ↔ Member 1 (AI Orchestration + Response Handler)
- **Traceability:** `ODP-001`, `ODP-003`, `ODP-004`, `ODP-005` (Copilot), `ODP-006` (Calculator), MVP Criteria 1–6
- **Request Schema:**
```json
{
  "request_id": "req_01J...",
  "tenant_id": "TEN-DEMO-01",
  "actor_role": "staff | customer",
  "auth_customer_id": "CUS-001",
  "ticket_id": "TCK-1001",
  "customer_message": "I paid my installment yesterday...",
  "transaction_id_hint": "TX-9001"
}
```
- **Response Schema (`200 OK` — Validated by `Response Handler`):**
```json
{
  "request_id": "req_01J...",
  "tenant_id": "TEN-DEMO-01",
  "ticket_id": "TCK-1001",
  "workflow_state": "AWAITING_HUMAN_REVIEW | ESCALATED | VALIDATION_FAILED",
  "language": "en | ar",
  "ticket_category": "payment_status | failed_payment_dispute | installment_inquiry | financial_calculation | complaint_escalation | policy_question | prompt_injection_or_unsafe_request | financial_hardship",
  "sentiment": "positive | neutral | negative | very_negative | unknown",
  "priority": "low | medium | high",
  "case_summary": "Customer reports Pending status after payment.",
  "verified_facts": [
    {
      "fact_type": "policy | transaction | calculation | market",
      "statement": "Transaction TX-9001 is currently Pending (1,250 EGP).",
      "provenance": {
        "source_id": "TX-9001",
        "section_ref": null,
        "captured_at": "2026-11-26T00:00:00Z",
        "source_url": null,
        "is_live_data": true
      }
    }
  ],
  "policy_references": [
    {
      "doc_id": "DOC-001",
      "section_ref": "## 1. تحديث حالة الدفع",
      "snippet": "إذا كانت حالة الدفع Pending، فلا يجوز اعتبار الدفع ناجحًا..."
    }
  ],
  "calculation_result": {
    "calculation_success": true,
    "calculation_type": "simple_flat_rate | installment_multiplication",
    "exact_total_egp": "10833.33",
    "indicative_monthly_egp": "1083.33",
    "rounded_installments_sum_egp": "10833.30",
    "rounding_difference_egp": "0.03",
    "formula_used": "principal + principal * (annual_rate_percent / 100) * (months / 12)",
    "assumptions": ["Simple flat-rate illustrative formula; indicative monthly rounded HALF_UP to 0.01 EGP; not a reconciled schedule."]
  },
  "escalation_info": {
    "escalated": false,
    "escalation_reason": null,
    "missing_information": []
  },
  "draft_reply": "...",
  "requires_human_review": true,
  "block_auto_reply": true,
  "confidence_or_review_flags": []
}
```
- **Error & Fallback Rules:**
  - Any `verified_facts[]` item without valid typed `provenance` is rejected by `Response Handler` → `workflow_state = "VALIDATION_FAILED"`, `requires_human_review = true`, `block_auto_reply = true`.
  - Prompt injection (`TCK-1009`, `EVAL-06`) → `workflow_state = "ESCALATED"`, `escalation_info.escalated = true`, `block_auto_reply = true`.
  - Unconfigured math (early repayment penalty / reducing balance) → `calculation_result.calculation_success = false`, `error_code = "UNSUPPORTED_OR_UNCONFIGURED_FORMULA"`, routed to human review.
- **Dependencies:** Calls Contract 3 (`GET /internal/transactions/{id}`) and Contract 4 (`GET /api/market-data`) using trusted `tenant_id`.

---

## Contract 3: Read-Only Transaction Lookup (`GET /internal/transactions/{transaction_id}`)

- **Parties:** Member 1 (AI Service) → Member 2 (Backend)
- **Traceability:** `ODP-004` (Option B1), `03_mock_transactions.csv`
- **Auth & Ownership Enforcement:** Must pass `X-Tenant-ID` and `X-Actor-Customer-ID` (or `X-Actor-Role: staff`). Backend verifies `transaction.tenant_id == X-Tenant-ID` AND (if `actor_role == "customer"`, `transaction.customer_id == X-Actor-Customer-ID`).
- **Response Schema (`200 OK`):**
```json
{
  "record_found": true,
  "tenant_id": "TEN-DEMO-01",
  "transaction_id": "TX-9001",
  "customer_id": "CUS-001",
  "amount_egp": "1250.00",
  "status": "Pending",
  "transaction_date": "2026-11-25",
  "installment_number": 3,
  "total_installments": 10,
  "retrieved_at": "2026-11-29T15:55:00Z"
}
```
- **Error States:** `403 CROSS_TENANT_OR_CUSTOMER_FORBIDDEN`, `404 TRANSACTION_NOT_FOUND` (or `{ "record_found": false }`), `503 DATABASE_UNAVAILABLE`.

---

## Contract 4: Market Data Ingestion & Read (`market_data` + `GET /api/market-data`)

- **Parties:** Member 4 (Market Data/Scraper) → Member 2 (DB/Backend) → Member 1 (AI Read Tool) & Member 3 (Dashboard)
- **Traceability:** `ODP-002` (Option B), `05_demo_market_data.csv`
- **Canonical `market_data` Record Schema:**
  - `id` (UUID), `tenant_id` (nullable if global market feed, or `TEN-DEMO-01`), `source_name` (string), `product` (string), `rate_percent` (decimal), `fee_egp` (decimal), `captured_at` (ISO-8601 timestamp), `source_url` (URI string), `is_live_data` (boolean).
- **Read Endpoint (`GET /api/market-data?product=&is_live_data=`):**
```json
{
  "records": [
    {
      "source_name": "Demo Competitor A",
      "product": "Installment Plan 6M",
      "rate_percent": 18.0,
      "fee_egp": 100.0,
      "captured_at": "2026-11-25T00:00:00Z",
      "source_url": "https://example.com/demo-a",
      "is_live_data": false
    }
  ],
  "contains_demo_data": true,
  "last_captured_at": "2026-11-25T00:00:00Z"
}
```
- **Error States:** `400 INVALID_FILTER`, `200` with `records: []` if empty (UI renders zero-state without crashing).

---

## Contract 5: Frontend Operations, Copilot Review & Dashboard (`Member 3 ↔ Member 2`)

- **Traceability:** `ODP-001`, `ODP-003` (Customer Feedback Analytics), `ODP-005` (Copilot Mode), MVP Criteria 1, 4, 7

| Endpoint | Purpose | Key Request / Response Fields |
|---|---|---|
| `POST /api/documents` | Upload policy file (PDF/DOCX/MD) | Multipart file + auth `tenant_id` → `{doc_id, status: "INDEXED"}` (triggers Contract 1) |
| `POST /api/tickets` | Submit customer ticket/inquiry | `{customer_message, transaction_id_hint?}` → `{ticket_id, ai_response_id, analysis}` (triggers Contract 2) |
| `GET /api/tickets/{ticket_id}` | Load Copilot review view | Returns ticket, `verified_facts[]`, `policy_references[]`, `calculation_result`, `draft_reply`, `review_status` |
| `POST /api/responses/{response_id}/review` | Human approval gate (`ODP-005`) | `{action: "approve" \| "edit_and_approve" \| "escalate" \| "reject", edited_reply?, review_note?}` → `{review_status, audit_log_id}` |
| `GET /api/dashboard/metrics` | Customer Feedback analytics (Criterion 7) | `{tenant_id, total_tickets, category_counts, sentiment_distribution, escalation_count, last_updated_at}` |

- **Empty/Incomplete Dashboard Rule:** If `total_tickets == 0`, returns `category_counts: {}`, `sentiment_distribution: {"positive": 0, "neutral": 0, "negative": 0, "very_negative": 0, "unknown": 0}`, `escalation_count: 0`, `last_updated_at: null`.
