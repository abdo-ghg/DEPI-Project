# PHASE 1 — December 5 Manual Rehearsal Checklist

**Purpose:** Close `DEF-001` (Interactive Chrome Browser Verification) and capture backup screenshots for the December 6 committee presentation.  
**Rule:** Do **not** check a box until actually observed in the live Chrome window.

---

## Pre-Rehearsal Setup
- [ ] Start services outside sandbox: `$env:GEMINI_API_KEY="<KEY>"; python run.py`
- [ ] Open Chrome to `http://localhost:8501`
- [ ] Confirm sidebar **Check Backend Health** → `Backend OK: {'status': 'ok'}`
- [ ] Confirm sidebar **AI Mode** → `Gemini (gemini-2.5-flash)`
- [ ] As **Staff (`USR-STAFF-01`)**, upload `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md` in **Tab 2** (`indexed_chunks: 5`)

## Interactive Customer Chat & Copilot Flow
- [ ] **1. Open Customer AI Chat (Tab 1)** as `Customer CUS-001 — TEN-DEMO-01 (USR-CUS-001)`
- [ ] **2. Submit Arabic message:** `أنا دفعت القسط أمس لكن حالة العملية TX-9001 لا تزال Pending في التطبيق، ما السبب؟` (with TX hint `TX-9001`)
- [ ] **3. Verify conversation persistence:** Copy `Active Session ID` (`CONV-...`), confirm `⏳ Pending Human Approval` badge is shown and draft is hidden
- [ ] **4. Open Copilot Review Queue (Tab 4)** as `Staff — TEN-DEMO-01 (USR-STAFF-01)`
- [ ] **5. Edit and approve** the response (`✏️ Edit & Approve`)
- [ ] **6. Return to the same customer conversation** in Tab 1 as `CUS-001` (select same `CONV-...` and click **🔄 Refresh Chat Status**)
- [ ] **7. Verify approved response visibility:** Confirm `✅ Approved by Support Staff` and edited Arabic text appear
- [ ] **8. Submit English message** in Tab 1 (`Calculate total of 6 installments if each installment is 1,250 EGP`) and approve in Tab 4 (`7500.00 EGP`)
- [ ] **9. Test rejection & escalation:** Reject one ticket in Tab 4 (`❌ Reject` → customer sees revised-response placeholder) and escalate one dispute (`🚨 Escalate` → `ESCALATED_TO_SPECIALIST`)
- [ ] **10. Test transaction access permissions (Tab 7):** As `CUS-001`, look up `TX-9001` (200 OK) vs. `TX-9002` (`403 CROSS_CUSTOMER_FORBIDDEN`)
- [ ] **11. Verify Dashboard (Tab 5) & Market Intelligence (Tab 6):** Confirm charts load and `is_live_data = false` warning banner displays
- [ ] **12. Capture screenshots** of successful flows (AR chat approved, EN calculation, Copilot queue, Security 403, Market warning) as committee backup
