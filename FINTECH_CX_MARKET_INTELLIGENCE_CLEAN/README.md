# 🏦 FinTech CX & Financial Intelligence Platform (Phase 1 MVP)

منصة **FinTech SaaS** متكاملة لخدمة العملاء الذكية، استرجاع السياسات المؤسسية (**ChromaDB Hybrid RAG**)، حساب الأقساط ومواعيد السداد بدقة مالية (**Python Decimal**)، وتحليلات الأرباح والتنبؤ بتحقيق التارجت (**Pandas + NumPy + Plotly**)، مع عزل كامل بين واجهة العميل ولوحة تحكم الموظفين.

- **🔗 مستودع GitHub:** https://github.com/mohamedkhaled2004713/fintech-cx-market-intelligence
- **🌐 نسخة العرض التفاعلية (GitHub Pages Static Demo):** https://mohamedkhaled2004713.github.io/fintech-cx-market-intelligence/

> **ملاحظة:** نسخة GitHub Pages هي عرض تفاعلي ثابت (`HTML/CSS/JS`) لمحاكاة الواجهة والخدمات في المتصفح بدون خادم Python. لتشغيل الذكاء الاصطناعي الحقيقي (**Gemini + ChromaDB RAG + FastAPI + SQLite**)، شغّل المشروع محليًا عبر `python run.py`.

---

## 📋 جدول المحتويات
1. [المشكلة والحل](#-المشكلة-والحل)
2. [المعمارية وتدفق البيانات](#-المعمارية-وتدفق-البيانات)
3. [المميزات والوحدات الرئيسية](#-المميزات-والوحدات-الرئيسية)
4. [الأمان وعزل البيانات](#-الأمان-وعزل-البيانات)
5. [هيكل المشروع](#-هيكل-المشروع)
6. [واجهات البرمجة (API Endpoints)](#-واجهات-البرمجة-api-endpoints)
7. [البيانات التجريبية ومعالجة البيانات (Preprocessing)](#-البيانات-التجريبية-ومعالجة-البيانات-preprocessing)
8. [التثبيت والتشغيل](#-التثبيت-والتشغيل)
9. [بيانات الدخول التجريبية](#-بيانات-الدخول-التجريبية)
10. [الاختبارات الآلية (23/23 Passed)](#-الاختبارات-الآلية-2323-passed)

---

## 🎯 المشكلة والحل

### التحديات التي تعالجها المنصة:
- **ضغط التذاكر المتكررة:** أسئلة متكررة حول تأخر ظهور القسط، طرق الدفع، مواعيد الاستحقاق، وفترة السماح.
- **خطر هلوسة الذكاء الاصطناعي:** نماذج اللغة العامة قد تخترع رسومًا أو نسب فائدة أو حالات معاملات غير صحيحة.
- **حساسية البيانات المالية:** ضرورة منع أي عميل أو مؤسسة (`Tenant`) من الاطلاع على بيانات عميل أو مؤسسة أخرى.
- **غياب الرؤية التنفيذية:** حاجة الإدارة لربط المعاملات المعلقة والفاشلة بتحقيق تارجت الأرباح السنوي ورضا العملاء.

### الحل المقدم:
- **Hybrid RAG (ChromaDB + TF-IDF):** يقيّد الردود بملفات سياسات الشركة المرفوعة فقط.
- **توجيه هجين ذكي (Smart Routing + HITL):** الرد التلقائي الفوري على الاستفسارات العامة والسياسات والحسابات، وتحويل الحالات المالية الحساسة فقط لطابور مراجعة الموظفين.
- **حاسبة حتمية (`Decimal`):** جميع الحسابات المالية وجداول الأقساط تتم برمجيًا بدون أي حسابات من LLM.

---

## 🏗️ المعمارية وتدفق البيانات

```text
[Streamlit UI (Dark Glassmorphism)]
   │  ├── Client View (AI Chat + Shortcuts + Installments + Feedback)
   │  └── Staff View  (RAG Upload + Ticket Analysis + HITL Queue + Intelligence + Market + TX Explorer)
   ▼
[FastAPI Backend + Server-Side Bearer Auth]
   ├── 1. Deterministic Prompt-Injection Gate (detect_prompt_injection)
   ├── 2. Hybrid Orchestrator (analyze_ticket)
   │     ├── Router & Synthesis: GeminiProvider (gemini-3.5-flash-lite) ──fallback──▶ OfflineDeterministicProvider
   │     ├── RAG Retrieval: TenantRAGStore (ChromaDB Dense + TF-IDF Sparse)
   │     ├── DB Tool: Transaction Ownership Verification (verify_transaction_ownership)
   │     └── Math Tool: Python Decimal Calculator (ROUND_HALF_UP)
   └── 3. ResponseHandler Provenance & HITL Gate
         ├── AUTO_APPROVED (Greetings, General Inquiry, Policy, Market, Calculations, Policy How-To)
         └── AWAITING_HUMAN_REVIEW / ESCALATED (TX Disputes, Failed Deductions, Hardship, Escalations)
```

---

## ✨ المميزات والوحدات الرئيسية

### 1. بوابة تسجيل الدخول وفصل الصلاحيات (`src/frontend/app.py`)
- **حساب العميل (`client`):** يرى فقط:
  - 💬 **المساعد الذكي (Customer AI Chat)** مع **6 اختصارات خدمات سريعة** (`دفعت القسط ومسمعش`، `طرق الدفع المتاحة`، `مواعيد الأقساط وفترة السماح`، `السداد المبكر`، `اتخصم مبلغ والعملية فشلت`، `حاسبة 6 أقساط × 1250`).
  - 🧮 **أقساطي وحاسبة السداد:** عرض الخطط النشطة + حاسبة تفاعلية من **3 إلى 120 شهرًا (10 سنوات)** + جدول مواعيد السداد الشهري.
  - ⭐ **تقييم الخدمة:** إرسال تقييم من 1–5 نجوم ورأي مكتوب حسب جانب الخدمة.
- **حساب الموظف (`staff`):** يرى كامل لوحات التشغيل والتحليلات والإدارة.

### 2. نظام ChromaDB Hybrid RAG (`src/rag/indexer.py`)
- استخراج النصوص من `.md` و `.txt` و `.docx` و `.pdf`.
- تقطيع المستندات إلى أجزاء متداخلة (`_split_long_section`) وتخزينها في مجموعات **ChromaDB** المعزولة لكل مؤسسة (`tenant_<id>`) باستخدام تضمين ثنائي اللغة (`OfflineBilingualEmbeddingFunction`) مدمج مع **TF-IDF**.
- إعادة فهرسة المستندات تلقائيًا من قاعدة البيانات عند تشغيل الخادم (`_reload_rag_from_db`) مع تحميل دليل السياسات الشامل `02_comprehensive_company_policies.md` افتراضيًا.

### 3. الذكاء التحليلي والأرباح والتنبؤ بالتارجت (`src/analytics/preprocessing.py`)
- تنظيف البيانات وإزالة التكرارات وتعويض القيم الناقصة ومعالجة القيم الشاذة (`IQR`) وهندسة الخصائص بـ **Pandas + NumPy**.
- لوحة **Intelligence Dashboard** تضم:
  - توزيع المعاملات جغرافيًا (خريطة تفاعلية).
  - حجم المعاملات الشهري (يناير – نوفمبر 2026).
  - المدفوعات حسب وسيلة الدفع وتصنيف التذاكر والمخاطرة.
  - **محرك الأرباح والتارجت والتنبؤ (`build_profit_target_forecast`):** مقارنة الأرباح الشهرية والسنوية بالتارجت، التنبؤ بنهاية السنة عبر الانحدار الخطي (`np.polyfit`)، وتوليد توصيات عملية لتحصيل المعاملات المعلقة (`Pending`) واسترداد الفاشلة (`Failed`).
  - **لوحة تقييمات وآراء العملاء:** متوسط التقييم، نسبة الرضا، مؤشر NPS، توزيع النجوم، وجدول المراجعات.

### 4. طابور المراجعة البشرية وأدوات الموظف
- **أداة تحليل التذاكر (`Ticket Analysis`):** فحص رسائل العملاء المعقدة باللغة العربية مع عرض التصنيف، المشاعر، الأولوية، والسياسات المستشهد بها.
- **طابور المراجعة (`Copilot Review Queue`):** يعرض افتراضيًا التذاكر الحساسة التي تنتظر قرار الموظف (`موافقة`، `تعديل وموافقة`، `تصعيد`، `رفض`).
- **سجل المعاملات (`Transaction Explorer`):** عرض كل معاملات المؤسسة والبحث الفوري عن أي معاملة.

---

## 🔒 الأمان وعزل البيانات

1. **التحقق من الهوية على الخادم (`src/security/auth.py`):** استخراج `tenant_id` و `customer_id` و `role` من Bearer Token الموثوق في الخادم فقط.
2. **عزل المستأجرين والعملاء:** منع أي وصول عابر للمؤسسات أو العملاء (`HTTP 403`) في المحادثات، المعاملات، المستندات، وخطط التقسيط.
3. **الحماية من حقن الأوامر (`detect_prompt_injection`):** فحص حتمي قبل استدعاء LLM لمنع محاولات تجاوز السياسات أو كشف بيانات عملاء آخرين.
4. **بوابة التحقق من المصادر (`_response_handler`):** التحقق من وجود `provenance` صحيح لكل حقيقة مستخدمة في الرد.
5. **نظافة المفاتيح:** قراءة `GEMINI_API_KEY` من متغيرات البيئة فقط وعدم تخزينه في الكود أو المستودع.

---

## 📁 هيكل المشروع

```text
FINTECH_CX_MARKET_INTELLIGENCE/
├── run.py                                  # مشغّل موحّد للـ FastAPI + Streamlit
├── requirements.txt                        # الاعتماديات المطلوبة
├── README.md                               # التوثيق الشامل للمشروع
├── .streamlit/config.toml                  # إعدادات الثيم الداكن
├── docs/                                   # نسخة العرض التفاعلية لـ GitHub Pages
│   ├── index.html
│   └── fintech_bg.jpg
├── src/
│   ├── config.py                           # الإعدادات ومسارات البيانات والتوكنات التجريبية
│   ├── agents/
│   │   ├── gemini_provider.py              # عميل Gemini REST API (gemini-3.5-flash-lite)
│   │   └── orchestrator.py                 # المنسّق الهجين وبوابة Provenance & HITL
│   ├── analytics/
│   │   └── preprocessing.py                # تنظيف البيانات + جدول الأقساط + توقع الأرباح والتارجت
│   ├── api/
│   │   └── app.py                          # تطبيق FastAPI بجميع نقاط النهاية
│   ├── db/
│   │   ├── models.py                       # نماذج SQLAlchemy
│   │   └── session.py                      # تهيئة SQLite وحقن البيانات التجريبية
│   ├── frontend/
│   │   ├── app.py                          # واجهة Streamlit (Dark Glassmorphism)
│   │   └── assets/fintech_bg.jpg           # خلفية FinTech المخصصة
│   ├── rag/
│   │   └── indexer.py                      # محرك ChromaDB + TF-IDF Hybrid RAG
│   ├── security/
│   │   └── auth.py                         # المصادقة والعزل وفحص Prompt Injection
│   └── tools/
│       └── calculator.py                   # الحاسبة المالية الحتمية (Decimal)
├── tests/                                  # الاختبارات الآلية (23 اختبارًا)
├── 03_KNOWLEDGE_BASE_AND_RAG/              # ملفات السياسات النموذجية والشاملة
├── 04_TEST_DATA/                           # ملفات CSV/JSON التجريبية
└── 00_PROJECT_CONTROL/                     # وثائق المشروع والتقارير وملفات الـ Infographic
```

---

## 🔌 واجهات البرمجة (API Endpoints)

| الطريقة | المسار | الوصف | الصلاحية |
|---|---|---|---|
| `GET` | `/health` | فحص حالة الخادم | عام |
| `GET` | `/api/provider-status` | حالة محرك الذكاء الاصطناعي (`Gemini` / `Offline`) | عام |
| `POST` | `/api/documents` | رفع وفهرسة مستند في ChromaDB Hybrid RAG | Staff |
| `GET` | `/api/documents` | عرض المستندات المفهرسة للمؤسسة | Authenticated |
| `POST` | `/api/tickets` | تحليل تذكرة وتوليد الرد المقترح | Authenticated |
| `GET` | `/api/responses` | عرض طابور المراجعة | Staff |
| `POST` | `/api/responses/{response_id}/review` | اعتماد / تعديل / تصعيد / رفض الرد | Staff |
| `POST` | `/api/chat/messages` | إرسال رسالة في شات الدعم الذكي | Authenticated |
| `GET` | `/api/chat/conversations` | قائمة المحادثات | Authenticated |
| `GET` | `/api/chat/conversations/{conversation_id}` | سجل محادثة محددة | Owner / Staff |
| `GET` | `/api/transactions` | قائمة معاملات المؤسسة (أو العميل) | Authenticated |
| `GET` | `/api/transactions/{transaction_id}` | الاستعلام عن معاملة محددة | Owner / Staff |
| `GET` | `/api/installments/plans` | خطط التقسيط المعالجة وجداول السداد | Owner / Staff |
| `POST` | `/api/installments/simulate` | حاسبة محاكاة الأقساط (1–120 شهرًا) | Authenticated |
| `POST` | `/api/feedback` | إرسال تقييم ورأي العميل | Authenticated |
| `GET` | `/api/feedback/analytics` | لوحة تحليلات رضا العملاء و NPS | Staff |
| `GET` | `/api/analytics/intelligence` | لوحة التحليلات المالية والتنبؤ بالتارجت | Authenticated |
| `GET` | `/api/dashboard/metrics` | ملخص مقاييس التذاكر | Staff |
| `GET` | `/api/market-data` | بيانات مقارنة السوق والمنافسين | Authenticated |

---

## 📊 البيانات التجريبية ومعالجة البيانات (Preprocessing)

- `03_KNOWLEDGE_BASE_AND_RAG/02_comprehensive_company_policies.md`: دليل السياسات الشامل (تأخر ظهور القسط، طرق الدفع، فترة السماح، السداد المبكر، فشل العملية مع الخصم، الضائقة المالية).
- `04_TEST_DATA/03_mock_transactions.csv`: **27 معاملة** موزعة من يناير إلى نوفمبر 2026 (`Successful`, `Pending`, `Failed`).
- `04_TEST_DATA/07_installment_plans_raw.csv`: بيانات عقود تقسيط خام تحتوي على تكرارات وقيم ناقصة وتواريخ غير صالحة لتشغيل خط أنابيب التنظيف بـ Pandas/NumPy.
- `04_TEST_DATA/05_demo_market_data.csv`: بيانات مقارنة أسعار الفائدة والرسوم مع المنافسين (`is_live_data = false`).
- `CustomerFeedback` Seed Data: **10 تقييمات عربية** محقونة تلقائيًا لعرض لوحة آراء العملاء فورًا.

---

## 🚀 التثبيت والتشغيل

### 1. استنساخ المستودع وتثبيت الاعتماديات
```bash
git clone https://github.com/mohamedkhaled2004713/fintech-cx-market-intelligence.git
cd fintech-cx-market-intelligence
pip install -r requirements.txt
```

### 2. إعداد مفتاح Gemini (اختياري)
في حال عدم ضبط المفتاح، يعمل النظام تلقائيًا بوضع `OfflineDeterministicProvider`:

**Windows PowerShell:**
```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

**Linux / macOS:**
```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

### 3. تشغيل الخادم والواجهة معًا
```bash
python run.py
```
- **واجهة المستخدم (Streamlit):** `http://127.0.0.1:8501`
- **توثيق API التفاعلي (Swagger):** `http://127.0.0.1:8000/docs`

---

## 🔐 بيانات الدخول التجريبية

| الدور | اسم المستخدم | كلمة المرور | الصلاحيات |
|---|---|---|---|
| **العميل** | `client` | `123` | الشات الذكي + الاختصارات + أقساطي وحاسبة السداد + تقييم الخدمة |
| **الموظف** | `staff` | `admin` | جميع التبويبات ولوحات الذكاء والمراجعة وقاعدة المعرفة |

---

## 🧪 الاختبارات الآلية (`23/23 Passed`)

```bash
python -m pytest tests/ -v
```

تغطي الاختبارات:
- الحاسبة المالية الحتمية (`tests/test_calculator.py`)
- الأمان، حقن الأوامر، وعزل المؤسسات والعملاء (`tests/test_security_and_isolation.py`)
- محرك Gemini، التبديل للوضع المحلي عند الخطأ/Timeout، بوابة Provenance، ومحادثات HITL (`tests/test_chat_and_gemini.py`)
- الاختبار الشامل للـ API (`tests/test_e2e_api.py`)
- معالجة البيانات والترحيب التلقائي (`tests/test_analytics_and_greeting.py`)
- ChromaDB Hybrid RAG، تقييمات العملاء، جدول الأقساط، الاختصارات الستة، وتوقعات الأرباح (`tests/test_new_features.py`)
