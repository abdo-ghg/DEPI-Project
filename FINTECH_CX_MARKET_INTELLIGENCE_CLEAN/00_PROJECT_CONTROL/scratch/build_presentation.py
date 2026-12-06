"""Generate PHASE_1_COMMITTEE_PRESENTATION.pptx using python-pptx."""

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT_PPTX = ROOT / "00_PROJECT_CONTROL" / "PHASE_1_COMMITTEE_PRESENTATION.pptx"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

NAVY = RGBColor(0x0F, 0x29, 0x4A)
TEAL = RGBColor(0x0D, 0x94, 0x88)
DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x47, 0x55, 0x69)
LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AMBER = RGBColor(0xB4, 0x53, 0x09)


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_title_slide(title_text: str, subtitle_text: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, NAVY)

    tbox = slide.shapes.add_textbox(Inches(0.9), Inches(2.0), Inches(11.5), Inches(1.8))
    tf = tbox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = WHITE

    sbox = slide.shapes.add_textbox(Inches(0.9), Inches(4.0), Inches(11.5), Inches(1.6))
    stf = sbox.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = subtitle_text
    sp.font.size = Pt(20)
    sp.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)


def add_bullet_slide(title_text: str, bullets: list[tuple[str, str]], footer: str = "FinTech CX & Market Intelligence MVP | Phase 1 Committee Review (Synthetic Demo)"):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, LIGHT_BG)

    # Top bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tbox = slide.shapes.add_textbox(Inches(0.7), Inches(0.22), Inches(12.0), Inches(0.7))
    tf = tbox.text_frame
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    # Content box
    cbox = slide.shapes.add_textbox(Inches(0.8), Inches(1.35), Inches(11.7), Inches(5.4))
    ctf = cbox.text_frame
    ctf.word_wrap = True

    for idx, (head, body) in enumerate(bullets):
        p = ctf.paragraphs[0] if idx == 0 else ctf.add_paragraph()
        p.space_after = Pt(12)
        r1 = p.add_run()
        r1.text = f"• {head}: "
        r1.font.size = Pt(18)
        r1.font.bold = True
        r1.font.color.rgb = TEAL if idx % 2 == 0 else NAVY

        r2 = p.add_run()
        r2.text = body
        r2.font.size = Pt(17)
        r2.font.color.rgb = DARK

    # Footer
    fbox = slide.shapes.add_textbox(Inches(0.7), Inches(6.95), Inches(12.0), Inches(0.4))
    ftf = fbox.text_frame
    fp = ftf.paragraphs[0]
    fp.text = footer
    fp.font.size = Pt(11)
    fp.font.color.rgb = MUTED


add_title_slide(
    "FinTech CX & Market Intelligence SaaS (MVP)",
    "Bilingual (AR/EN) Customer AI Chat, Copilot Human-in-the-Loop Governance,\n"
    "Tenant-Isolated RAG & Deterministic Financial Tools\n\n"
    "Committee Discussion: December 6, 2026 | Phase 1 Status: Demo-Ready on Synthetic Data",
)

add_bullet_slide(
    "1. Problem Statement & MVP Scope",
    [
        ("Challenge", "FinTech support teams face bilingual (Arabic/English) inquiries, strict compliance risks, and manual market rate tracking."),
        ("Customer AI Chat", "Conversational AR/EN interface backed by persistent ChatConversation/ChatMessage + Ticket/AIResponse models."),
        ("Copilot HITL Gate (ODP-005)", "No AI draft is ever auto-sent; staff approve, edit & approve, escalate, or reject before customer delivery."),
        ("Market Intelligence", "Tenant-scoped competitor rate table with explicit synthetic-data labeling (Member 4 owns live scraper)."),
        ("Non-Production Scope", "MVP validated on synthetic data only; production deployment requires PostgreSQL, TLS, and separate authorization."),
    ],
)

add_bullet_slide(
    "2. End-to-End Hybrid Architecture",
    [
        ("1. Server-Side Auth (ODP-001)", "Bearer token resolves trusted tenant_id and customer_id; client-supplied IDs are never trusted."),
        ("2. Deterministic Pre-Screen", "Regex prompt-injection filter runs outside and before any LLM call."),
        ("3. LLM Router & Synthesis", "GeminiProvider (gemini-2.5-flash) classifies intent/sentiment and synthesizes grounded replies."),
        ("4. Authorized Tools", "Tenant-isolated RAG, Deterministic Decimal Calculator, Read-Only TX Lookup, Market Data Read."),
        ("5. Response Handler (ODP-003)", "Typed provenance gate validates every fact and forces block_auto_reply=True, requires_human_review=True."),
    ],
)

add_bullet_slide(
    "3. Live Gemini vs. Offline Deterministic Provider",
    [
        ("LLMProvider Protocol", "Clean abstraction shared by GeminiProvider and OfflineDeterministicProvider."),
        ("Live Gemini Integration", "Uses GEMINI_API_KEY via x-goog-api-key header (never hardcoded, never logged, never exposed to UI)."),
        ("Automatic Safe Fallback", "On missing key, timeout, quota limit, or API error, orchestrator falls back to OfflineDeterministicProvider."),
        ("Full Transparency", "Every response carries ai_provider_mode ('gemini', 'offline_deterministic', 'offline_fallback', or 'deterministic_security_gate')."),
        ("Test Hygiene", "Automated unit/integration tests mock Gemini; live Gemini connectivity verified separately with real API calls."),
    ],
)

add_bullet_slide(
    "4. Sparse RAG Architecture & Disclosed Limitations",
    [
        ("Current Implementation", "TenantRAGStore uses scikit-learn TF-IDF with bilingual AR/EN synonym expansion and Section 6 FAQ exclusion."),
        ("Strict Tenant Isolation", "Indexes and queries are partitioned per tenant_id; cross-tenant retrieval returns 0 foreign chunks."),
        ("Why Sparse-Only in MVP", "ChromaDB ONNX dense embeddings require outbound model downloads blocked in offline/sandbox environments."),
        ("Known Limitation", "Lexical/TF-IDF matching can miss deep semantic paraphrases compared to dense vector embeddings."),
        ("Phase 2 Upgrade Path", "Drop-in hybrid BM25 + dense vector index once persistent vector DB & offline embedding weights are provisioned."),
    ],
)

add_bullet_slide(
    "5. Deterministic Tools & Financial Accuracy",
    [
        ("Zero LLM Arithmetic", "Gemini never performs financial math; calculations execute in Python Decimal (ROUND_HALF_UP, 2 decimals)."),
        ("Rounding Disclosure (ODP-006)", "Simple flat-rate and installment multiplication explicitly disclose rounding differences."),
        ("Unsupported Math Refusal", "Early-repayment penalty or unconfigured formulas are refused and flagged for human review."),
        ("Authorized TX Lookup (ODP-004)", "verify_transaction_ownership() enforces tenant_id + customer_id in code, returning HTTP 403 on violations."),
        ("Market Data Provenance", "Every market fact requires captured_at, non-null source_url, and explicit is_live_data boolean."),
    ],
)

add_bullet_slide(
    "6. Security, Isolation & Human Approval (ODP-001 to ODP-006)",
    [
        ("Tenant Isolation (ODP-001)", "Verified in RAG, transactions, chat conversations, review queue, and dashboard metrics."),
        ("Customer Ownership (ODP-004)", "Customers cannot query other customers' transactions or chat sessions even within the same tenant."),
        ("Prompt Injection Defense", "Deterministic pre-screening blocks instruction overrides and cross-customer data exfiltration attempts."),
        ("Typed Provenance Gate (ODP-003)", "Facts missing required source_id/section_ref/captured_at trigger VALIDATION_FAILED + escalation."),
        ("Mandatory HITL (ODP-005)", "Customer Chat hides unapproved drafts behind safe placeholders until staff explicitly approve."),
    ],
)

add_bullet_slide(
    "7. Evaluation Methodology & Measurable Evidence",
    [
        ("Automated Test Suite", "16/16 pytest tests passing (Calculator 5, Chat & Gemini 7 mocked, E2E API 1, Security/Isolation 3)."),
        ("Structured Evaluation", "25/25 checks passing across 12 TCK tickets (AR/EN), 8 EVAL behavioral cases, and 5 security checks."),
        ("Deterministic vs. LLM", "Auth, injection blocking, math, provenance, and HITL flags are deterministic; Gemini handles NLU/drafting."),
        ("Day 4 Live E2E & Browser", "Verified AR/EN chat, edit-and-approve, reject, escalate, and Streamlit UI with live Gemini API."),
        ("Integrity Standard", "No expected labels were modified to pass tests; all synthetic-data limitations are explicitly disclosed."),
    ],
)

add_bullet_slide(
    "8. Known Limitations, Member 4 Handoff & Next Steps",
    [
        ("Synthetic Data Only", "Transactions, policies, and market records are demo datasets; NOT production-ready."),
        ("Infrastructure Gaps", "SQLite (single-node), no TLS, demo Bearer token registry, and synchronous Gemini calls."),
        ("Member 4 Boundary", "Member 4 owns the external web scraper; Member 1 integrates read-only MarketData via agreed schema."),
        ("December 5 Rehearsal", "Full dry-run of all 7 Streamlit tabs, AR/EN chat approval flow, and security demos."),
        ("December 6 Committee", "Live demonstration + architecture & security Q&A."),
    ],
)

prs.save(str(OUT_PPTX))
print(f"Saved presentation to {OUT_PPTX}")
