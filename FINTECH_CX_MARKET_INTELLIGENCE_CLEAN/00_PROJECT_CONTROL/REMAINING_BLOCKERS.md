# Remaining Blockers, Waiver Options & Test Data Recommendations

> **Status:** `PHASE 0.6 – REFINED DECISION PACKAGE – PENDING USER APPROVAL`  
> **Date:** 2026-11-28

---

## 1. Missing Historical Architecture Documents (V3.1 – V3.3)

| Document | Workspace Status | Rule |
|---|---|---|
| **Architecture Review V3.1** | ❌ Missing (not recovered) | Do **not** reconstruct from memory or treat as recovered. |
| **Architecture Review V3.2** | ❌ Missing (not recovered) | Do **not** reconstruct from memory or treat as recovered. |
| **Architecture Review V3.3** | ❌ Missing (not recovered) | Do **not** reconstruct from memory or treat as recovered. |

### Historical-Document Waiver Option (`PENDING USER DECISION`)
Because V3.1–V3.3 do not exist in the workspace, proceeding to an approved architecture baseline requires **one** of the following explicit user actions:
- **Option W1 (Recover):** User uploads/provides V3.1, V3.2, and/or V3.3 into `02_ARCHITECTURE_AND_DESIGN/` so they can be reviewed before baseline approval.
- **Option W2 (Formal Waiver):** User explicitly waives V3.1–V3.3 as unavailable/superseded historical artifacts, establishing the **Phase 0.6 Approved Decisions (ODP-001..006 + Technical Stack)** as the new authoritative baseline (V1.0/V4.0) without pretending V3.1–V3.3 were ever reviewed.

---

## 2. Pending User Decisions (ODP-001 to ODP-006)

| Decision ID | Topic | Status |
|---|---|---|
| **ODP-001** | Multi-Tenancy (Retain Option B: Day-1 4-layer `tenant_id` isolation; defer API key/widget UI) | `PENDING` |
| **ODP-002** | Market Intelligence (Retain Option B: Structured SQL vs. Unstructured Vector DB; document PRD deviation) | `PENDING` |
| **ODP-003** | Final Agent Roster (Retain Hybrid; Customer Feedback = Dashboard analytics; Response Handler = validation gate) | `PENDING` |
| **ODP-004** | Transaction Lookup (Retain deterministic Backend tool; evaluate synthetic `contracts` dataset for `TCK-1004`) | `PENDING` |
| **ODP-005** | Human-in-the-Loop (**Open / Not Finalized:** Copilot Mode vs. Risk-Based Hybrid vs. PRD Widget) | `PENDING` |
| **ODP-006** | Financial Calculator (Retain limited simple flat-rate `Decimal` scope; refuse unconfigured math) | `PENDING` |
| **Tech Stack** | LLM Provider, Vector DB (`pgvector` vs. `Chroma/Qdrant/FAISS`), Frontend (`React/Next.js` vs. `Streamlit`) | `PENDING` |

---

## 3. Recommended Test Data Additions (Pending Explicit Authorization)

> ⚠️ **Neither file below has been created.** Explicit user authorization is required before generating or adding any new test files.

1. **Synthetic Contracts / Installment Schedule Dataset (`04_TEST_DATA/07_mock_contracts_demo.csv` — Proposed):**
   - *Purpose:* Enable end-to-end testing of `TCK-1004` (*"عايز أعرف القسط الشهري كام وفاضل عليا كام قسط"*) and Policy Sec 2 (*"يجب الرجوع إلى بيانات العقد أو جدول الأقساط"*).
   - *Labeling:* Must be clearly marked synthetic/demo only (`is_synthetic=true`), linked to `CUS-004` / `TX-9004` without altering existing `03_mock_transactions.csv`.
2. **PDF Export of Company Policy (`03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.pdf` — Proposed):**
   - *Purpose:* PRD MVP Phase 1 specifies *"Upload single policy document (PDF)"* and Project Plan Sec 8 demo scenario specifies uploading a policy file. Currently only `.docx` and `.md` exist.
   - *Constraint:* Must be a lossless format conversion of `01_sample_company_policy.docx` / `.md` with zero content changes.
3. **Additional Recommended Test Cases (Post-Approval):**
   - Cross-tenant isolation tests (`Tenant A` attempting to query `Tenant B` documents/transactions).
   - Mixed-language (`AR + EN` in a single message) ticket tests.

---

## 4. Prerequisites Before Phase 1 Authorization

Phase 1 (coding, DB creation, APIs, RAG, agents) remains **NOT AUTHORIZED** until:
1. User resolves **Option W1 or W2** for missing V3.1–V3.3 documents.
2. User approves **ODP-001 through ODP-006** (including choosing an option for open **ODP-005**).
3. User + Team confirm **LLM provider**, **Vector DB**, and **Frontend framework** (`TECHNICAL_STACK_COMPARISON.md`).
4. User explicitly authorizes (or declines) creating the synthetic `contracts` dataset and `.pdf` policy copy.
