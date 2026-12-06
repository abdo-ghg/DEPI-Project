# PHASE 1 — Browser Smoke Test Report

**Project:** FinTech CX & Market Intelligence SaaS MVP  
**Date:** 2026-11-29  
**Target Environment:** Localhost outside sandbox (`python run.py` with `GEMINI_API_KEY`)

---

## 1. Execution Summary

| Check | Status | Details |
|---|---|---|
| Backend Startup (`uvicorn` on `127.0.0.1:8000`) | ✅ **PASS** | Started cleanly outside sandbox (`Application startup complete`). |
| Backend Health (`GET /health`) | ✅ **PASS** | Returned `{'status': 'ok'}`. |
| Provider Status (`GET /api/provider-status`) | ✅ **PASS** | Returned `{'mode': 'gemini', 'gemini_configured': True, 'model': 'gemini-2.5-flash'}`. |
| Streamlit Startup (`localhost:8501`) | ✅ **PASS** | Started cleanly; `GET http://localhost:8501` returned `HTTP 200` (`len=4876`). |
| Interactive Chrome Browser Automation | ⚠️ **BLOCKED** | Chrome remote debugging (`DevToolsActivePort`) is not enabled on this host. |

---

## 2. Interactive Browser Blocker Details

When the browser automation agent attempted to connect to Chrome for interactive UI clicking/screenshots, it failed with:
- `Could not connect to Chrome. Check if Chrome is running and remote debugging is enabled by going to chrome://inspect/#remote-debugging.`
- `Cause: Could not find DevToolsActivePort for chrome at C:\Users\GENO\AppData\Local\Google\Chrome\User Data\DevToolsActivePort (ENOENT)`

Per evaluation integrity rules, interactive UI steps (clicking Streamlit tabs, submitting chat messages in the rendered DOM, and capturing browser screenshots) are **not claimed as passed** until executed in a live browser session.

---

## 3. Manual Browser Verification Checklist (For Dec 5 Rehearsal)

Run `python run.py` with `$env:GEMINI_API_KEY` set, open `http://localhost:8501` in Chrome, and verify:
- [ ] Sidebar **Check Backend Health** shows `Backend OK: {'status': 'ok'}` and **AI Mode: Gemini (`gemini-2.5-flash`)**.
- [ ] **Tab 2 (Knowledge Base Upload):** Upload `03_KNOWLEDGE_BASE_AND_RAG/01_sample_company_policy.md`.
- [ ] **Tab 1 (Customer AI Chat):** Send AR & EN messages as `CUS-001`; verify `⏳ Pending Human Approval` badge.
- [ ] **Tab 4 (Copilot Review Queue):** Switch actor to `USR-STAFF-01`; approve/edit/reject/escalate; return to Tab 1 and verify `✅ Approved by Support Staff`.
- [ ] **Tab 5 (CX Analytics Dashboard):** Verify ticket count, escalations, and charts render.
- [ ] **Tab 6 (Market Intelligence):** Verify synthetic/demo warning (`is_live_data = false`) and table render.
- [ ] Capture screenshots for the December 6 committee deck/demo backup.
