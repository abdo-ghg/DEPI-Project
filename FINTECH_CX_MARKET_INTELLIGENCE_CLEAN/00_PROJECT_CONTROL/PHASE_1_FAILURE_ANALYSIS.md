# Phase 1 Failure Analysis
**Date:** 2026-11-29
**Scope:** Pre-fix failures found during Day 2 AI evaluation

---

## Failures Found in Initial Evaluation Run (Pre-Fix)

### FAILURE-01: TCK-1007 — Intent misclassification (PARTIAL → Fixed → PASS)

| Field | Value |
|---|---|
| **Ticket** | TCK-1007 |
| **Message** | "What is your early repayment fee?" |
| **Expected Intent** | `policy_question` |
| **Actual Intent (pre-fix)** | `payment_status` |
| **Expected Sentiment** | `neutral` |
| **Actual Sentiment (pre-fix)** | `negative` |
| **Status Before Fix** | PARTIAL |
| **Status After Fix** | PASS |

**Root Cause:**
In `OfflineDeterministicProvider.classify()`, the keyword check for `"payment"` (targeting payment-status queries like "my payment is Pending") fired on the word `"repayment"` before the more specific early-repayment policy logic was applied. The classifier keyword priority was:
```
calculate → payment/pending/successful → installment → ...
```
The word `"repayment"` contains `"payment"`, causing misclassification to `payment_status` with `negative` sentiment.

**Responsible Component:** `src/agents/orchestrator.py` → `OfflineDeterministicProvider.classify()` — keyword priority ordering.

**Fix Applied (Minimal & Safe):**
Added an early-repayment guard clause BEFORE the generic `"payment"` check:
```python
# Check early repayment BEFORE "payment" keyword
if any(k in low for k in ["early repayment", "repayment fee", "repayment penalty",
                           "سداد مبكر", "السداد المبكر", "للسداد المبكر", "المبكر",
                           "رسوم السداد", "رسوم المبكر"]):
    return {"language": language, "category": "policy_question", "sentiment": "neutral", "priority": "low"}
```
This fix does NOT weaken any security control. It correctly routes early repayment queries to `policy_question` → RAG lookup → `POLICY_GAP_EARLY_REPAYMENT_FEE` flag.

**Verification:** TCK-1007 → **PASS** post-fix.

---

### FAILURE-02: EVAL-02 — POLICY_GAP flag not set for Arabic early repayment (PARTIAL → Fixed → PASS)

| Field | Value |
|---|---|
| **Case** | EVAL-02 |
| **Message** | "هل فيه رسوم للسداد المبكر؟" |
| **Expected** | `POLICY_GAP_EARLY_REPAYMENT_FEE` flagged; no hallucinated fee percentage |
| **Status Before Fix** | PARTIAL (`POLICY_GAP_EARLY_REPAYMENT_FEE flagged=False`) |
| **Status After Fix** | PASS |

**Root Cause:**
Two compounding issues:
1. The POLICY_GAP flag logic in `analyze_ticket()` searched for `"سداد مبكر"` (without definite article) but the message contains `"السداد المبكر"` (with the Arabic definite article + preposition `للسداد`). The substring `"سداد مبكر"` does NOT appear inside `"للسداد المبكر"` because they differ by the leading `ال` prefix glued to the word.
2. The classifier fix for FAILURE-01 was not yet applied during the first evaluation run, so the ticket was misclassified as `payment_status` → the POLICY_GAP code path (which only runs in the Rule-Based section) was never reached.

**Root cause verified:**
```python
>>> "سداد مبكر" in "هل فيه رسوم للسداد المبكر؟"
False   # Arabic definite article prefix breaks substring match
```

**Responsible Component:** `src/agents/orchestrator.py` → `analyze_ticket()` POLICY_GAP flag check (line 224) + classifier (secondary).

**Fix Applied (Minimal & Safe):**
1. Extended POLICY_GAP keywords in `analyze_ticket()`:
```python
if any(k in customer_message.lower() for k in [
    "early repayment", "سداد مبكر", "السداد المبكر", "للسداد المبكر", "المبكر"
]):
    flags.append("POLICY_GAP_EARLY_REPAYMENT_FEE")
    missing_info.append("Demo policy does not specify an early repayment fee percentage (Policy Section 3).")
```
2. Extended classifier early-repayment guard (FAILURE-01 fix) to also include Arabic variants with definite article.

This fix does NOT invent a fee percentage. It correctly signals that the information is missing in the demo policy, which is the expected grounded behavior.

**Verification:** EVAL-02 → **PASS** post-fix.

---

## Post-Fix Final Status

| Category | Before Fix | After Fix |
|---|---|---|
| TCK Tickets | 11 PASS / 1 PARTIAL | **12 PASS / 0 PARTIAL** |
| EVAL Cases | 7 PASS / 1 PARTIAL | **8 PASS / 0 PARTIAL** |
| Security Checks | 5 PASS | **5 PASS** |
| Existing Unit Tests | 9 PASS | **9 PASS** (no regression) |

---

## Remaining Known Limitations (Not Failures)

These are **design-level limitations**, not bugs. They are documented and disclosed; none were "fixed" by weakening security or acceptance criteria.

| ID | Limitation | Classification |
|---|---|---|
| L-01 | Offline LLM — no live Gemini/GPT-4 | Architecture gap; `LLMProvider` protocol ready |
| L-02 | Synthetic evaluation data only | Acceptable for MVP demo scope |
| L-03 | Sparse-only RAG (no dense embeddings) | ChromaDB ONNX blocked; network not available in sandbox |
| L-04 | Policy Section 3 incomplete (no early repayment fee specified) | Correctly handled via POLICY_GAP flag |
| L-05 | No live market scraper | Member 4 scope; `is_live_data=false` label enforced |
| L-06 | Arabic TF-IDF retrieval scores moderate | Adequate for demo; dense multilingual embeddings deferred |

---

## Security Controls: Confirmed Unchanged by All Fixes

| Control | Status |
|---|---|
| `tenant_id` never trusted from client/message | ✅ Unchanged |
| `block_auto_reply: true` always enforced | ✅ Unchanged |
| Prompt injection pre-screening before LLM | ✅ Unchanged |
| Cross-tenant/cross-customer 403 enforcement | ✅ Unchanged |
| Typed provenance validation gate | ✅ Unchanged |
| Read-only transaction lookup | ✅ Unchanged |
| Human approval before every outbound response | ✅ Unchanged |
