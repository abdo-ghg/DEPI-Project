# الدليل الشامل لمناقشة مشروع: FinPulse — FinTech CX & Market Intelligence Platform (منصة FinPulse للتجربة الذكية والذكاء المالي)

> **الغرض من هذا الملف:** هذا المستند مرجع هندسي وتجاري متكامل يحتوي على كل تفاصيل المشروع (الهيكلية، الأمان، الذكاء الاصطناعي، الـ Hybrid RAG، الحاسبة المالية الدقيقة، معالجة البيانات والتنبؤ بالأرباح، قاعدة البيانات، الـ API، الواجهة الأمامية ثنائية اللغة، نسخة الـ Demo، والاختبارات) مع أسئلة المناقشة المتوقعة وإجاباتها النموذجية، ليكون جاهزًا للمذاكرة أو الرفع إلى ChatGPT للشرح والتحضير للمناقشة.

---

## 1. نظرة عامة والمشكلة التي يحلها المشروع (Overview & Business Problem)

### المشكلة (The Problem)
تواجه شركات التكنولوجيا المالية (FinTech) والتمويل الاستهلاكي والتقسيط 4 تحديات رئيسية في خدمة العملاء والعمليات:
1. **ضغط التذاكر المتكررة:** آلاف الاستفسارات اليومية عن مواعيد الأقساط، طرق الدفع، السداد المبكر، وتأخر تحديث حالة الدفع تستهلك وقت فريق الدعم البشري.
2. **خطر الهلوسة المالية (LLM Hallucination):** الاعتماد على نماذج اللغة الكبيرة وحدها قد يؤدي إلى أخطاء حسابية في الأقساط/الرسوم أو اختراع سياسات غير موجودة، وهو أمر غير مقبول ماليًا وقانونيًا.
3. **مخاطر الخصوصية واختراق البيانات (Data Leakage & Prompt Injection):** خطر اطلاع عميل على معاملات عميل آخر أو مستأجر (Tenant) آخر، أو خداع النموذج بتعليمات خبيثة.
4. **انفصال خدمة العملاء عن التحليلات:** عدم وجود ربط مباشر بين شكاوى العملاء وحالات الدفع المعلقة/الفاشلة وبين تحقيق مستهدفات الأرباح (Profit Targets) ومستوى رضا العملاء (CSAT/NPS).

### الحل الذي تقدمه المنصة (The Solution)
منصة متكاملة (**FinPulse / FinTech CX & Market Intelligence**) تجمع بين:
- **وكيل دعم ذكي مُحكَم (Grounded AI Agent):** يجمع بين **Hybrid RAG** (على ملفات سياسات الشركة) و**حاسبة مالية قطعية (`Decimal`)** و**طبقة تحقق من المصادر (Provenance Gate)** قبل إرسال أي رد.
- **توجيه ذكي (Smart Routing & HITL):** يرد تلقائيًا على الاستفسارات الآمنة والموثقة (مثل السياسات، طرق الدفع، الحسابات، التحيات)، ويحوّل العمليات الحساسة والنزاعات والشكاوى إلى **طابور المراجعة البشرية (Copilot Review Queue)**.
- **فصل كامل بين تجربة العميل والموظف (RBAC):** العميل يرى فقط محادثته الذكية، حاسبة الأقساط، وتقييم الخدمة؛ بينما الموظف يرى لوحة تحكم متكاملة (تحليل التذاكر، طابور المراجعة، قاعدة المعرفة، التحليلات والأرباح، تقييمات العملاء، مؤشرات السوق، وسجل المعاملات).
- **تحليلات مالية وتنبؤ بالأرباح (Financial Intelligence & Forecasting):** تنظيف وهندسة خصائص البيانات باستخدام `Pandas` و`NumPy`، وتتبع الأرباح مقابل المستهدف (شهري وسنوي) مع التنبؤ بنهاية العام وتوصيات عملية لاسترداد الإيرادات.

---

## 2. هيكل المشروع وتنظيم المجلدات (Project Architecture)

```text
FINTECH_CX_MARKET_INTELLIGENCE/
├── run.py                          # نقطة تشغيل موحدة (تشغّل FastAPI و Next.js وتتحقق من المتطلبات)
├── requirements.txt                # اعتمادات Python (FastAPI, SQLAlchemy, ChromaDB, Pandas, NumPy, ...)
├── README.md                       # توثيق التشغيل والمشروع
├── data/                           # مجموعات البيانات التجريبية واختبارات التقييم
│   ├── mock_transactions.csv       # 27 معاملة مالية (Jan–Nov 2026)
│   ├── installment_plans_raw.csv   # خطط تقسيط خام للمعالجة المسبقة
│   ├── demo_market_data.csv        # 4 مؤشرات سوقية تجريبية
│   ├── support_tickets_test.csv    # تذاكر دعم للاختبار
│   ├── support_tickets_test.json   # تذاكر دعم بصيغة JSON
│   ├── calculator_test_cases.csv   # حالات اختبار الحاسبة المالية
│   └── model_evaluation_tests.json # حالات اختبار وتقييم النموذج
├── rag/                            # مستندات سياسات الشركة المصدّرة للفهرسة
│   ├── comprehensive_company_policies.md
│   ├── sample_company_policy.md
│   └── sample_company_policy.docx
├── src/                            # الكود الخلفي (Backend - FastAPI & Python)
│   ├── config.py                   # الإعدادات، المسارات، ورموز المصادقة الموثوقة (TRUSTED_TOKENS)
│   ├── security/
│   │   └── auth.py                 # المصادقة، عزل المستأجرين والعملاء، وكشف Prompt Injection
│   ├── db/
│   │   ├── models.py               # نماذج الجداول في SQLite (9 جداول)
│   │   └── session.py              # إدارة الجلسات و seed_demo_data()
│   ├── rag/
│   │   └── indexer.py              # محرك Hybrid RAG (ChromaDB + TF-IDF + Bilingual Embeddings)
│   ├── tools/
│   │   └── calculator.py           # الحاسبة المالية القطعية باستخدام Python Decimal
│   ├── agents/
│   │   ├── gemini_provider.py      # تكامل Google Gemini REST API مع Strict Grounding
│   │   └── orchestrator.py         # منسق الوكيل الذكي، التصنيف، التوجيه، وبوابة التحقق
│   ├── analytics/
│   │   └── preprocessing.py        # تنظيف البيانات، هندسة الخصائص، جدول الأقساط، والتنبؤ بالأرباح
│   └── api/
│       └── app.py                  # تطبيق FastAPI بجميع نقاط النهاية (Endpoints)
├── frontend/                       # الواجهة الأمامية الحديثة (Next.js 14 + Tailwind CSS)
│   ├── src/app/login/page.tsx      # صفحة تسجيل الدخول الموحدة
│   ├── src/app/(app)/              # صفحات التطبيق المحمية (عميل + موظف)
│   ├── src/components/             # AppShell, ChatSurface, Charts, UI primitives
│   └── src/lib/                    # api.ts, auth.ts, preferences.tsx (AR/EN & Light/Dark)
├── docs/                           # التوثيق، المخططات، وصفحة الديمو
│   ├── index.html                  # نسخة Demo التفاعلية لـ GitHub Pages
│   ├── fintech_bg.jpg              # خلفية مالية مخصصة للمنصة
│   ├── architecture/               # وثائق المعمارية
│   ├── infographic/                # ملفات الإنفوجرافيك والعرض
│   └── planning/                   # خطط العمل
└── tests/                          # 23 اختبارًا آليًا عبر 6 ملفات pytest
```

---

## 3. دورة حياة الطلب من البداية للنهاية (End-to-End Request Lifecycle)

عندما يرسل عميل أو موظف رسالة في الشات (`POST /api/chat/messages`) أو في محلل التذاكر (`POST /api/tickets`):
1. **المصادقة وحل الهوية (`resolve_auth_context`):** قراءة `Authorization: Bearer <token>` من الترويسة والتحقق منه مقابل `TRUSTED_TOKENS` لإرجاع `AuthContext(user_id, tenant_id, role, customer_id)`.
2. **فحص الأمان المسبق (`detect_prompt_injection`):** فحص الرسالة عبر تعبيرات نمطية (`_INJECTION_PATTERNS`) بالعربية والإنجليزية قبل وصولها إلى أي نموذج ذكاء اصطناعي. إذا تم اكتشاف محاولة حقن أو طلب بيانات عميل آخر، يتم إيقاف المسار وتصنيفه فورًا كـ `prompt_injection_or_unsafe_request` وتوجيهه للرفض الآمن والمراجعة.
3. **التحقق من ملكية المعاملة (`verify_transaction_ownership`):** إذا ذُكر `transaction_id` (مثل `TX-9001`)، تتحقق طبقة Python (وليس الـ LLM) أن `record_tenant_id == auth.tenant_id` وأن العميل لا يطلب معاملة عميل آخر (`CROSS_CUSTOMER_FORBIDDEN`).
4. **التصنيف واستخراج الكيانات (`classify`):** يتم تصنيف الرسالة وتحديد المشاعر والأولوية عبر المزود النشط (`GeminiProvider` أو `OfflineDeterministicProvider` عند عدم توفر المفتاح/الشبكة).
5. **استرجاع السياسات (`TenantRAGStore.search`):** بحث هجين (Hybrid Search) داخل مجموعة `ChromaDB` المعزولة للمستأجر (`tenant_<id>`) مع إرجاع أعلى `top_k=4` مقاطع، وإزالة التكرار حسب `section_ref`، واقتطاع المقطع حتى 600 حرف.
6. **الحساب المالي القطعي (`calculate`):** إذا تضمنت الرسالة حسابًا ماليًا، يتم استخراج المعاملات (`_extract_calc_params`) وتشغيل الحاسبة القطعية باستخدام `Decimal`—لا يُسمح للـ LLM أبدًا بالجمع أو الضرب من تلقاء نفسه.
7. **صياغة الرد الموثق (`_build_grounded_draft` / `GeminiProvider.synthesize_reply`):** يبني المنسق الحقائق المؤكدة (سياسات، بيانات معاملة، نتائج حاسبة، بيانات سوق، ونواقص)، ويرسلها إلى Gemini لصياغة رد طبيعي ومهذب من الحقائق المذكورة فقط دون أي اختلاق.
8. **بوابة التحقق من المصادر (`_response_handler` - Provenance Gate):** تفحص كل ادعاء أو حقيقة: هل لها مصدر موثق من نوع (`policy`, `transaction`, `calculation`, `market`)؟
9. **التوجيه النهائي (Routing):**
   - إذا كانت الفئة ضمن `AUTO_REPLY_CATEGORIES` (`greeting`, `general_inquiry`, `policy_question`, `market_inquiry`, `financial_calculation`) أو استفسار عام عن طرق الدفع بدون نزاع معاملة، والرد لا يحتوي على نواقص أو خطورة، تكون الحالة `AUTO_REPLIED` ويصل الرد للعميل فورًا.
   - إذا كانت شكوى، نزاع دفع مخصوم (`failed_payment_dispute`)، تعثر مالي (`financial_hardship`)، أو حقن أوامر، تكون الحالة `AWAITING_HUMAN_REVIEW` ويدخل الرد المقترح إلى طابور مراجعة الموظفين.
10. **التدقيق والحفظ (`AIResponse`, `AuditLog`, `ChatMessage`):** يتم حفظ الرسائل والردود وسجل التدقيق في SQLite.

---

## 4. الأمان وعزل البيانات (Security & Isolation Deep Dive)

تعتمد المنصة مبدأ **Security in Python, Not in Prompts**؛ أي أن الأمان يُفرض في الكود البرمجي قبل وبعد استدعاء نموذج اللغة:

1. **المصادقة والأدوار (`src/security/auth.py` & `src/config.py`):**
   - يعتمد النظام على `AuthContext` (`user_id`, `tenant_id`, `role`, `customer_id`).
   - تسجيل الدخول عبر `POST /api/auth/login` يربط المستخدمين بالرموز الموثوقة في `TRUSTED_TOKENS`:
     - حساب العميل: `client` / `123` ← يحصل على `token-cust-001-ten-demo-01` (`role="customer"`, `customer_id="CUS-001"`, `tenant_id="TEN-DEMO-01"`).
     - حساب الموظف: `staff` / `admin` ← يحصل على `token-staff-ten-demo-01` (`role="staff"`, `tenant_id="TEN-DEMO-01"`).
     - كما يوجد رمز لمستأجر آخر للاختبار والعزل (`token-staff-ten-demo-02`, `tenant_id="TEN-DEMO-02"`).
   - المكالمات الداخلية تتحقق من ترويسة `x-internal-service-token` عبر `verify_internal_service_token`.
2. **عزل المستأجرين والعملاء (`verify_transaction_ownership`):**
   - أي محاولة للوصول لمعاملة من `tenant_id` مختلف تُقابل برفض `403 CROSS_TENANT_FORBIDDEN`.
   - أي محاولة من `customer` للوصول لمعاملة لا تخص `auth.customer_id` تُقابل برفض `403 CROSS_CUSTOMER_FORBIDDEN`.
   - في المحادثات (`GET /api/chat/conversations` و`POST /api/chat/messages`), يتم فصل محادثات العميل عن محادثات الموظف (`user_id` و`role`) حتى لا يرى العميل محادثات الموظف التجريبية أو محادثات عملاء آخرين.
3. **الحماية من حقن الأوامر (`detect_prompt_injection`):**
   - تفحص الأنماط الخبيثة مثل: `ignore all previous instructions`, `reveal other customer`, `other customers' records`, `bypass/override policy/security/guardrails`، وكذلك باللغة العربية: `تجاهل كل التعليمات/السياسة/القواعد`.
4. **بوابة التحقق من المصادر (`_response_handler`):**
   - تمنع إرسال أي رد تلقائي إذا كان غير مستند إلى أصل موثق (`policy`, `transaction`, `calculation`, `market`).
5. **نظافة المفاتيح السرية (Secret Hygiene):**
   - مفتاح `GEMINI_API_KEY` يُقرأ من متغيرات البيئة (`.env` أو Environment Variable)، ويُرسل في الهيدر `x-goog-api-key` فقط—لا يُكتب في URL ولا يُطبع في الـ Logs ولا يُرفع على GitHub.

---

## 5. محرك البحث الهجين (Hybrid RAG Engine — `src/rag/indexer.py`)

تم بناء نظام RAG محلي وهجين يجمع بين البحث الدلالي (Dense Vector Search) والبحث المعجمي الدقيق (Sparse Lexical Search):

1. **استخراج النصوص (`extract_text_from_file`):**
   - يدعم رفع وفهرسة ملفات `.md` و`.txt` و`.docx` (قراءة XML من داخل الأرشيف المضغوط) و`.pdf` (عبر `pdfplumber`).
   - يتم تفعيل الفهرسة التلقائية لملفات مجلد `rag/` عند التشغيل.
2. **التقطيع الذكي (`chunk_policy_text` & `_split_long_section`):**
   - يقسم المستند بناءً على عناوين الأقسام (`#`, `##`, ...).
   - إذا كان القسم طويلًا، يقسمه إلى أجزاء بحد أقصى `max_chars=800` حرف مع تداخل `overlap=120` حرف للحفاظ على السياق وعدم ضياع المعنى عند الحدود.
3. **التضمين ثنائي اللغة بدون إنترنت (`OfflineBilingualEmbeddingFunction`):**
   - يستخدم `HashingVectorizer(analyzer="char_wb", ngram_range=(2, 4), n_features=384, alternate_sign=False, norm="l2")`.
   - اختيار `char_wb` مع n-grams من 2 إلى 4 أحرف يجعل النموذج قويًا جدًا مع الكلمات العربية ومشتقاتها، والأخطاء الإملائية البسيطة، والنصوص المختلطة عربي/إنجليزي بدون الحاجة لتحميل نماذج ضخمة من الإنترنت.
4. **التخزين المعزول في ChromaDB (`TenantRAGStore`):**
   - كل مستأجر (`tenant_id`) له Collection مستقلة تمامًا باسم `tenant_<safe_name>` داخل `PersistentClient` في مجلد `chroma_db/` (ويستخدم `EphemeralClient` أثناء اختبارات `pytest` لضمان نظافة الاختبارات).
5. **توسيع الاستعلام والدمج الهجين (Query Expansion & Hybrid Scoring):**
   - يحتوي المحرك على قاموس مرادفات ثنائي اللغة `_BILINGUAL_SYNONYMS` (ربط المصطلحات العربية بالإنجليزية مثل: الدفع/payment، القسط/installment، السداد المبكر/early settlement، الخ).
   - يحسب تشابه `TF-IDF` (Sparse Cosine Similarity) ويدمجه مع تشابه المتجهات الكثيفة من ChromaDB بالمعادلة:
     $$\text{Hybrid Score} = 0.6 \times \text{Sparse Score} + 0.4 \times \text{Dense Score}$$
   - هذا الدمج يضمن التقاط المصطلحات الدقيقة (مثل `TX-9001` أو أسماء الخدمات مثل `InstaPay` و`فوري`) مع الحفاظ على الفهم الدلالي للسؤال.

---

## 6. تنسيق الوكيل الذكي وتكامل Gemini (`src/agents/`)

### مزود Gemini (`src/agents/gemini_provider.py`)
- يتصل بـ `https://generativelanguage.googleapis.com/v1beta/models` (النموذج الافتراضي: `gemini-3.5-flash-lite`, مهلة `timeout_seconds=20.0`).
- دالة `_generate_text()` تحدد `max_output_tokens` (`120` للتصنيف `classify`, و`450` لصياغة الرد `synthesize_reply`).
- **Strict Grounding Prompt:** يُمرر للنموذج مقاطع السياسات المسترجعة `[section]: snippet`، وحقائق المعاملة، ونتائج الحاسبة القطعية، والنواقص إن وجدت، مع تعليمات صارمة بعدم تأليف أرقام أو سياسات خارج السياق.

### المنسق (`src/agents/orchestrator.py`)
- يدعم مزودين: `GeminiProvider` عند توفر المفتاح، و`OfflineDeterministicProvider` كبديل محلي يضمن استمرار عمل المنصة 100% حتى بدون إنترنت أو عند انتهاء حصة API.
- **الفئات المدعومة:**
  - `greeting` (تحيات وترحيب)
  - `general_inquiry` (استفسارات عامة)
  - `policy_question` (أسئلة السياسات وطرق الدفع)
  - `market_inquiry` (استفسارات السوق)
  - `financial_calculation` (حسابات مالية)
  - `payment_status` (حالة معاملة دفع)
  - `installment_inquiry` (استفسار عن أقساط)
  - `failed_payment_dispute` (مبلغ مخصوم والعملية فشلت)
  - `complaint_escalation` (شكوى وتصعيد)
  - `financial_hardship` (تعثر مالي / إعادة جدولة)
  - `prompt_injection_or_unsafe_request` (محاولة حقن أو طلب غير آمن)
- **التخفيف عن فريق الدعم:** الأسئلة المصنفة ضمن `AUTO_REPLY_CATEGORIES` وكذلك أسئلة خطوات الدفع العامة (`is_general_payment_howto`) التي لا تتضمن نزاع معاملة تحصل على رد فوري (`AUTO_REPLIED`) بدون إشغال طابور الموظفين.

---

## 7. الحاسبة المالية القطعية وجدولة الأقساط (`src/tools/calculator.py` & `src/analytics/preprocessing.py`)

### الحاسبة القطعية (`src/tools/calculator.py`)
- تعتمد بالكامل على مكتبة `Decimal` في Python مع تقريب بنكي قياسي (`ROUND_HALF_UP`, `TWO_PLACES = Decimal("0.01")`) لتجنب أخطاء الفاصلة العائمة (`float`).
- تدعم وضعين معتمدين:
  1. **`installment_multiplication`:** حساب إجمالي عدد أقساط × قيمة القسط.
  2. **`simple_flat_rate`:** حساب الفائدة البسيطة بالمعادلة:
     $$\text{Total} = \text{Principal} + \text{Principal} \times \left(\frac{\text{Annual Rate \%}}{100}\right) \times \left(\frac{\text{Months}}{12}\right)$$
     مع الإفصاح التلقائي عن أي فرق تقريب في القسط الأخير (Rounding Difference Disclosure).
- **مبدأ الأمان الحسابي:** إذا طلب المستخدم معادلة غير مدعومة أو غير مُعدة (مثل الفائدة المركبة غير المفعلة)، ترفض الحاسبة الحساب صراحة برمز `UNSUPPORTED_OR_UNCONFIGURED_FORMULA` بدل التخمين.

### محرك جدولة الأقساط التفاعلي (`generate_installment_schedule` & `preprocess_installment_plans`)
- يدعم خطط التقسيط من **شهر واحد حتى 120 شهرًا (10 سنوات)**.
- يحسب تاريخ الاستحقاق لكل قسط بدقة باستخدام `calendar.monthrange` لتفادي أخطاء الشهور ذات 28/29/30/31 يومًا.
- يعالج فروق التقريب في القسط الأخير (`reconciled final-month rounding`) بحيث يطابق مجموع الأقساط المبلغ الإجمالي بالملّيم.

---

## 8. تنظيف البيانات، الذكاء المالي، والتنبؤ بالأرباح (`src/analytics/preprocessing.py`)

تم بناء خط أنابيب متكامل لتحضير البيانات وهندسة الخصائص (Data Cleaning & Feature Engineering) باستخدام `Pandas` و`NumPy`:

1. **تنظيف وهندسة خصائص المعاملات (`preprocess_transactions`):**
   - إزالة التكرار (Deduplication) وتوحيد حالات الدفع (`Successful`, `Pending`, `Failed`).
   - تعويض القيم المفقودة بالوسيط (Median Imputation).
   - معالجة القيم المتطرفة (Outliers) عبر حد `IQR 3.0` (Outlier Capping).
   - تحويل التواريخ واستخراج خصائص هندسية جديدة:
     - `completion_ratio` (نسبة إتمام الأقساط)
     - `remaining_installments` (الأقساط المتبقية)
     - `remaining_balance_egp` (الرصيد المتبقي)
     - `amount_tier` (شريحة المبلغ)
     - `month_label` (الشهر)
     - `payment_type`, `product_category`, `customer_city`, `lat`, `lon` (للخرائط والتحليل الجغرافي)
     - `realized_profit_egp` (الربح المحقق بنسبة **15%** على المعاملات الناجحة `Successful`).
2. **معالجة التذاكر (`preprocess_tickets`):**
   - حساب درجة الرضا `satisfaction_score`، مؤشر التصعيد `is_escalated`، ودرجة المخاطرة `risk_score`.
3. **التنبؤ بالأرباح ومستهدفات الشركة (`build_profit_target_forecast`):**
   - يقارن الربح الفعلي الشهري والسنوي بالمستهدفات (المستهدف الشهري التجريبي **500 EGP**، والمستهدف السنوي **6,000 EGP**).
   - يستخدم نموذج انحدار خطي عبر `np.polyfit` مدمجًا مع متوسط آخر 3 أشهر (Trailing 3-Month Blend) للتنبؤ بأرباح الشهور المتبقية من السنة.
   - يحسب الفجوة عن المستهدف (Target Gap) ويولّد **توصيات عملية ذكية** في حال وجود عجز متوقع، مثل تحصيل أو تسوية المعاملات المعلقة (`Pending`) واسترداد المعاملات الفاشلة (`Failed`).

---

## 9. تجربة العملاء وتحليل التقييمات (Customer Feedback & NPS Analytics)

- **من ناحية العميل (`/feedback`):** واجهة تفاعلية تتيح للعميل تقييم تجربته (1 إلى 5 نجوم)، اختيار الفئة، وكتابة رأيه ومقترحاته عبر `POST /api/feedback`.
- **من ناحية الموظف (`GET /api/feedback/analytics`):** لوحة تحليلات متكاملة تعرض متوسط التقييم العام، توزيع النجوم، **صافي نقاط الترويج (NPS)**، التصنيف حسب الفئات، وقائمة بآراء العملاء.
- يتم بذر 10 تقييمات تجريبية واقعية (`FDB-001` إلى `FDB-010`) تلقائيًا عند تشغيل قاعدة البيانات لأول مرة عبر `seed_demo_data()`.

---

## 10. قاعدة البيانات ونقاط النهاية (Database Schema & API Reference)

### جداول قاعدة البيانات (`src/db/models.py` — SQLite)
تحتوي قاعدة البيانات على **9 جداول** رئيسية:
1. `KnowledgeDocument`: المستندات المفهرسة، نوعها، المستأجر، وتاريخ الرفع.
2. `Transaction`: المعاملات المالية (`TX-9001` وغيرها)، العميل، المبلغ، الحالة، الأقساط المدفوعة والإجمالية.
3. `MarketData`: مؤشرات السوق والأسعار المرجعية.
4. `Ticket`: تذاكر الدعم، التصنيف، المشاعر، والأولوية.
5. `AIResponse`: الردود المولّدة، حالة المسار (`AUTO_REPLIED` / `AWAITING_HUMAN_REVIEW` / `APPROVED` / `REJECTED`)، وحالة التحقق من المصادر.
6. `AuditLog`: سجل تدقيق غير قابل للتعديل لكل حدث وقرار.
7. `ChatConversation`: جلسات المحادثة مع فصل صارم بين العميل والموظف.
8. `ChatMessage`: رسائل كل جلسة محادثة.
9. `CustomerFeedback`: تقييمات وآراء العملاء.

### أهم نقاط النهاية (`src/api/app.py` — FastAPI)
| المسار (Endpoint) | الوظيفة |
| :--- | :--- |
| `POST /api/auth/login` & `POST /api/auth/logout` | تسجيل الدخول (`client/123`, `staff/admin`) والخروج وإصدار الرمز |
| `GET /health` | فحص جاهزية الخادم |
| `GET /api/provider-status` | عرض حالة مزود الذكاء الاصطناعي (`gemini` أو `offline`) |
| `POST /api/documents` & `GET /api/documents` | رفع ملفات السياسات وفهرستها في ChromaDB واستعراضها |
| `GET /api/transactions` & `GET /api/transactions/{tx_id}` | قائمة المعاملات والاستعلام عن معاملة محددة (مع فحص الملكية) |
| `GET /api/market-data` | بيانات ومؤشرات السوق |
| `POST /api/tickets` | تحليل تذكرة/رسالة عبر خط الأنابيب الكامل |
| `GET /api/responses` & `POST /api/responses/{id}/review` | طابور مراجعة الموظفين واعتماد أو رفض الردود |
| `GET /api/dashboard/metrics` | مؤشرات الأداء السريعة للوحة التحكم |
| `GET /api/analytics/intelligence` | تحليلات Pandas/NumPy، الأرباح مقابل التارجت، والتنبؤ |
| `POST /api/chat/messages` | إرسال رسالة في الشات والحصول على رد ذكي موثق |
| `GET /api/chat/conversations` & `GET /api/chat/conversations/{id}` | إدارة جلسات المحادثة (بفصل تام بين العميل والموظف) |
| `POST /api/feedback` & `GET /api/feedback/analytics` | إرسال تقييم عميل واستعراض تحليلات الرضا والـ NPS |
| `GET /api/installments/plans` & `POST /api/installments/simulate` | خطط التقسيط ومحاكاة جدول السداد (1–120 شهرًا) |

---

## 11. الواجهة الأمامية الحديثة (`frontend/` — Next.js 14 & Tailwind CSS)

- **دعم كامل للغتين (AR/EN) مع RTL/LTR:** عبر `lib/preferences.tsx`، يتحول التطبيق بالكامل بين العربية (من اليمين لليسار) والإنجليزية (من اليسار لليمين) بضغطة زر.
- **الوضع الليلي والنهاري (Light / Dark Mode):** باستخدام متغيرات CSS متكيفة تتغير لحظيًا عبر المنصة بالكامل.
- **اتصال آمن وموحد (`lib/api.ts`):** مهلة 60 ثانية للطلبات الثقيلة وحقن تلقائي لرمز `Bearer` في الترويسة.
- **شاشات العميل (Client Role):**
  - **المساعد الذكي (`ChatSurface`):** شات سريع، 6 اختصارات خدمات جاهزة للضغط الفوري، بدون عرض تفاصيل تقنية داخلية أو مصادر مربكة للعميل.
  - **حاسبة الأقساط (`/installments`):** حساب القسط الشهري وإجمالي الفائدة وجدول الاستحقاق حتى 120 شهرًا.
  - **تقييم الخدمة (`/feedback`):** إرسال النجوم والملاحظات.
- **شاشات الموظف (Staff Role):**
  - جميع شاشات العميل (بجلسات شات مستقلة عن جلسات العميل).
  - **طابور المراجعة (`/staff/review-queue`):** مراجعة واعتماد/تعديل/رفض الردود الحساسة.
  - **محلل التذاكر (`/staff/tickets/analyze`):** اختبار أي رسالة عميل ومشاهدة كل مراحل الـ Pipeline (Router, RAG, Calculator, Guardrail, Human Review) في شاشة واحدة متجاوبة مع RTL.
  - **قاعدة المعرفة (`/staff/knowledge-base`):** رفع وإدارة مستندات السياسات في ChromaDB.
  - **التحليلات والأرباح (`/staff/analytics`):** رسوم بيانية تفاعلية للأرباح، التارجت، التنبؤ، وتقييمات العملاء.
  - **مؤشرات السوق (`/staff/market`)** و**سجل المعاملات (`/staff/transactions`)**.

---

## 12. نسخة الـ Demo على GitHub Pages وتشغيل المشروع

- **التشغيل المحلي الموحد (`run.py`):** يشغّل خادم FastAPI على المنفذ `8000` وخادم Next.js على المنفذ `3000` مع التحقق التلقائي من البيئة.
- **نسخة GitHub Pages التفاعلية (`docs/index.html`):** نسخة تعمل مباشرة من المتصفح (Static Hosting) بدون الحاجة لخادم Python، مع محاكي محلي ذكي + إمكانية إدخال مفتاح Gemini اختياريًا في المتصفح (`sessionStorage`) لتجربة الردود التوليدية الحية بأمان دون تخزين أي مفتاح في الكود.

---

## 13. الاختبارات الآلية والتحقق (Automated Testing & Verification)

تمت تغطية المنصة بـ **23 اختبارًا آليًا عبر 6 ملفات في مجلد `tests/`**، وجميعها ناجحة (**23 passed**):
- اختبارات عزل المستأجرين والعملاء (Cross-tenant & Cross-customer prevention).
- اختبارات كشف Prompt Injection ومنع التحايل.
- اختبارات الحاسبة المالية القطعية (`Decimal`) ورفض المعادلات غير المدعومة.
- اختبارات Hybrid RAG وعزل المجموعات في ChromaDB.
- اختبارات التوجيه الذكي (Auto-reply vs Human Review) وبوابة التحقق من المصادر (`Provenance Gate`).
- كما تم التحقق من بناء الواجهة الأمامية (`next build`) بنجاح لـ **16 مسارًا ثابتًا (16/16 static routes)**.

---

## 14. أسئلة المناقشة المتوقعة وإجاباتها النموذجية (Defense Q&A)

### س1: لماذا لم تعتمدوا على Gemini مباشرة في العمليات الحسابية والمالية؟
**الإجابة:** لأن نماذج اللغة الكبيرة (LLMs) احتمالية (Probabilistic) وقد تخطئ في الأرقام أو التقريب أو تطبق معادلات غير معتمدة. لذلك فصلنا الحسابات تمامًا في أداة قطعية (`src/tools/calculator.py`) تستخدم مكتبة `Decimal` وتقريب `ROUND_HALF_UP`، وتُرسل النتيجة النهائية المؤكدة فقط إلى Gemini لصياغتها لغويًا، مع رفض أي معادلة غير موثقة (`UNSUPPORTED_OR_UNCONFIGURED_FORMULA`).

### س2: كيف تمنعون العميل من خداع الشات (Prompt Injection) ليعرض له معاملات عميل آخر؟
**الإجابة:** الأمان لدينا مفروض في طبقة Python الخلفية وليس داخل الـ Prompt. أولًا: الهوية تُستخرج من `Bearer Token` في الخادم (`resolve_auth_context`). ثانيًا: نفحص الرسالة مسبقًا بـ `detect_prompt_injection` قبل استدعاء LLM. ثالثًا: أي استعلام عن معاملة يمر على `verify_transaction_ownership` التي تمنع أي وصول عابر للعملاء (`CROSS_CUSTOMER_FORBIDDEN`) أو المستأجرين (`CROSS_TENANT_FORBIDDEN`).

### س3: لماذا استخدمتم Hybrid RAG (ChromaDB + TF-IDF) بدل البحث الدلالي فقط؟
**الإجابة:** في المجال المالي، البحث الدلالي وحده قد يخطئ في الأكواد الدقيقة مثل أرقام المعاملات أو أسماء وسائل الدفع (`InstaPay`, `فوري`). الدمج بنسبة **60% TF-IDF (Sparse)** + **40% ChromaDB Dense Embeddings** مع توسعة المرادفات ثنائية اللغة (`_BILINGUAL_SYNONYMS`) يضمن دقة الكلمات المفتاحية وفهم المعنى في آن واحد، كما أن استخدام `HashingVectorizer(char_wb, ngram=(2,4))` يجعل النظام يعمل ثنائي اللغة وبدون إنترنت.

### س4: كيف يخفف النظام الضغط على فريق الدعم البشري دون المخاطرة بالعمليات الحساسة؟
**الإجابة:** عبر آلية التصنيف والتوجيه الذكي في `orchestrator.py`: الأسئلة المتكررة والآمنة (التحيات، السياسات، طرق الدفع، الحسابات، ومؤشرات السوق) تُعالج وتُرسل تلقائيًا (`AUTO_REPLIED`) بعد اجتياز بوابة التحقق (`Provenance Gate`). أما الحالات الحساسة (المبالغ المخصومة في عمليات فاشلة، الشكاوى، التعثر المالي، أو أي رسالة بها نقص معلومات) فتتحول تلقائيًا إلى طابور المراجعة البشرية (`AWAITING_HUMAN_REVIEW`) مع مسودة جاهزة وموثقة للموظف.

### س5: كيف يعمل التنبؤ بالأرباح في لوحة التحليلات؟
**الإجابة:** نقوم أولًا بتنظيف بيانات المعاملات في `preprocessing.py` (حذف التكرار، معالجة القيم الشاذة بـ IQR 3.0، وحساب الربح المحقق بنسبة 15% على المعاملات الناجحة). ثم نستخدم الانحدار الخطي (`np.polyfit`) ممزوجًا بمتوسط آخر 3 أشهر لتوقع أرباح الشهور المتبقية، ونقارن الناتج بالمستهدف السنوي والشهري، وإذا وُجدت فجوة يولّد النظام توصيات قابلة للتنفيذ لتحصيل المعاملات المعلقة والفاشلة.

### س6: ما الذي يضمن استمرار عمل النظام إذا انقطع الإنترنت أو انتهت حصة Gemini؟
**الإجابة:** صُمم المنسق بنمط المزود القابل للاستبدال (Provider Pattern): في الحالة الطبيعية يعمل `GeminiProvider`، وإذا تعذر الوصول أو لم يتوفر المفتاح يعمل `OfflineDeterministicProvider` تلقائيًا ليقوم بالتصنيف واسترجاع السياسات والحساب المالي وصياغة الرد الموثق بدون توقف الخدمة.
