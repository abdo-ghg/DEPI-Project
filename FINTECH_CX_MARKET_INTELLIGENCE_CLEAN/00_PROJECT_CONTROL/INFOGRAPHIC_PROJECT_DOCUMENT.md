# Project Document: FinTech CX & Financial Intelligence Platform (Phase 1 MVP)

> **Purpose of this file:** Structured technical & functional overview designed for generating a visual **Architecture & Product Infographic**.

---

## 1. Project Identity
- **Project Name:** FinTech CX & Financial Intelligence Platform
- **Category:** Enterprise FinTech Customer Experience (CX), Hybrid RAG Support Copilot & Financial Analytics SaaS
- **Languages Supported:** Bilingual (Arabic + English)
- **Architecture:** FastAPI Backend + Streamlit Dark Glassmorphism UI + SQLite + ChromaDB + Gemini LLM + Deterministic Python Decimal Engine

---

## 2. Core Problem Solved
FinTech and installment platforms face four major challenges:
1. **High Support Volume:** Customers repeatedly ask about payment status, payment methods, grace periods, and installment schedules.
2. **AI Hallucination Risk:** Generic chatbots invent interest rates, fees, or transaction statuses.
3. **Data Silos & Privacy Risks:** Customer financial records and tenant policies must never leak across accounts or tenants.
4. **Lack of Actionable Financial & CX Visibility:** Management needs real-time profit vs. target tracking, forecasting, and customer satisfaction insights.

---

## 3. System Architecture & Workflow (Visual Flow)
1. **Role-Based Access Control (Login Gate):**
   - **Client (`client` / `123`):** Sees only AI Support Chat (with Quick Service Shortcuts), My Installments & Payment Schedule Calculator, and Service Rating.
   - **Staff (`staff` / `admin`):** Full access to Knowledge Base (RAG), Ticket Analysis, Copilot Review Queue, Intelligence & Profit/Forecast Dashboard, Customer Feedback Analytics, Market Intelligence, and Transaction Explorer.
2. **Security & Isolation Layer:**
   - Server-side Bearer token resolution (`tenant_id` and `customer_id` never trusted from client body).
   - Deterministic Prompt Injection Pre-Screening before the LLM.
   - Transaction ownership verification (`verify_transaction_ownership`).
3. **Hybrid RAG Engine (`ChromaDB + TF-IDF`):**
   - Uploaded `.md`, `.docx`, `.pdf` files are split into overlapping chunks (`_split_long_section`) and stored in tenant-isolated ChromaDB collections + TF-IDF sparse index.
   - Bilingual synonym expansion (Arabic ↔ English).
4. **Hybrid AI Orchestrator & Provenance Gate:**
   - **Router:** Gemini (`gemini-3.5-flash-lite`) with automatic `OfflineDeterministicProvider` fallback.
   - **Smart Routing (ODP-005):**
     - **Auto-Reply (`AUTO_APPROVED`):** Greetings, general inquiries, company policy questions, market inquiries, deterministic calculations, and general payment how-to questions.
     - **Human-in-the-Loop (`Copilot Review Queue`):** Specific transaction disputes (`TX-xxx`), failed deductions, financial hardship, and escalations require staff approval before reaching the customer.
   - **Deterministic Calculator (`Decimal`):** Exact `ROUND_HALF_UP` financial math with full rounding disclosure.

---

## 4. Key Platform Modules & Capabilities (Infographic Blocks)

| Module | What It Does | Key Tech / Metric |
|---|---|---|
| **1. Customer AI Chat + 6 Quick Shortcuts** | Instant policy answers + one-click service shortcuts (delayed payment, payment methods, grace period, early repayment, failed deduction, 6-installment calc) | Gemini + ChromaDB Hybrid RAG |
| **2. Installments & Schedule Calculator** | Shows customer's active plans, paid vs. remaining installments, exact monthly due dates, and interactive simulator (3–120 months / 10 years) | Python `Decimal` + Pandas/NumPy Preprocessing |
| **3. Customer Feedback & Staff Analytics** | Customers rate 1–5 stars by service aspect; Staff sees average rating, positive rate %, NPS proxy, and review logs | `POST /api/feedback`, `GET /api/feedback/analytics` |
| **4. Financial & CX Intelligence Dashboard** | Interactive filters, geographic bubble map, monthly volume trend, payment method donut, ticket risk bars | Pandas + NumPy + Plotly Dark |
| **5. Profit, Target & Forecast Engine** | Tracks monthly/annual realized profit (`15%` margin on Successful TX) vs. target, forecasts year-end via linear regression, and generates recovery recommendations | NumPy `polyfit` + Actionable Alerts |
| **6. Staff Copilot Review Queue & Explorer** | Filtered queue for sensitive human-review cases + full Tenant Transaction Explorer | FastAPI + SQLite + AuditLog |

---

## 5. Quality, Reliability & Verification
- **Automated Test Suite:** **23 / 23 tests passing** (`pytest`) covering calculator precision, tenant/customer isolation, prompt injection defense, ChromaDB Hybrid RAG, Gemini fallback, feedback analytics, installment schedule preprocessing, and all 6 quick chat shortcuts.
- **Tech Stack Summary:** Python 3.10 • FastAPI • Streamlit • ChromaDB • Scikit-Learn (TF-IDF & Hashing) • Pandas • NumPy • Plotly • SQLAlchemy (SQLite) • Google Gemini API.
