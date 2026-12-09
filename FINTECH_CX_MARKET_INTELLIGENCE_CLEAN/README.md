# 🏦 سند (Sanad) · FinTech CX & Financial Intelligence Platform

منصة متكاملة لخدمة العملاء الذكية، استرجاع السياسات المؤسسية (**ChromaDB Hybrid RAG**)، حساب الأقساط ومواعيد السداد بدقة مالية (**Python Decimal**)، وتحليلات الأرباح والتنبؤ بتحقيق التارجت (**Pandas + NumPy**)، بواجهة **Next.js 14** ثنائية اللغة (**عربي / إنجليزي**) تدعم **الوضع الليلي والنهاري**.

- **🔗 مستودع الفريق:** https://github.com/abdo-ghg/DEPI-Project/tree/main/FINTECH_CX_MARKET_INTELLIGENCE_CLEAN
- **🌐 نسخة العرض التفاعلية (GitHub Pages):** https://mohamedkhaled2004713.github.io/fintech-cx-market-intelligence/

---

## 📁 هيكل المشروع

```text
FINTECH_CX_MARKET_INTELLIGENCE/
├── run.py                      # مشغّل موحّد للخادم الخلفي (FastAPI) والواجهة (Next.js)
├── requirements.txt            # اعتماديات Python
├── README.md
├── frontend/                   # واجهة Next.js 14 + Tailwind CSS (عربي/إنجليزي + ليلي/نهاري)
├── src/                        # الخادم الخلفي (FastAPI)
│   ├── config.py               # الإعدادات ومسارات البيانات والتوكنات
│   ├── agents/                 # GeminiProvider + المنسّق الهجين وبوابة HITL
│   ├── analytics/              # معالجة البيانات (Pandas/NumPy) + التنبؤ بالأرباح + جداول الأقساط
│   ├── api/                    # نقاط نهاية FastAPI + المصادقة + CORS
│   ├── db/                     # نماذج SQLAlchemy وتهيئة SQLite
│   ├── rag/                    # محرك ChromaDB + TF-IDF Hybrid RAG
│   ├── security/               # العزل التام وفحص Prompt Injection
│   └── tools/                  # الحاسبة المالية الحتمية (Decimal)
├── rag/                        # مستندات سياسات الشركة المرجعية للـ RAG
├── data/                       # ملفات البيانات (المعاملات، الأقساط، السوق، التقييمات)
├── docs/                       # نسخة GitHub Pages + وثائق التصميم والهندسة
└── tests/                      # الاختبارات الآلية (23 اختبارًا)
```

---

## 🚀 طريقة التشغيل لأي شخص من الفريق

### المتطلبات الأساسية
- **Python 3.10+**
- **Node.js 18+** (لتشغيل واجهة Next.js)

### خطوات التشغيل
```bash
# 1. تثبيت اعتماديات Python
pip install -r requirements.txt

# 2. (اختياري) ضبط مفتاح Gemini — وبدونه يعمل النظام بالوضع المحلي تلقائيًا
# Windows PowerShell:
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"

# 3. تشغيل الخادم الخلفي والواجهة معًا (يثبت frontend تلقائيًا في أول مرة)
python run.py
```

- **الواجهة الأمامية (Next.js):** http://localhost:3000
- **الخادم الخلفي (FastAPI Docs):** http://127.0.0.1:8000/docs

### 🔐 بيانات الدخول التجريبية
| الدور | اسم المستخدم | كلمة المرور | الصلاحيات |
|---|---|---|---|
| **العميل** | `client` | `123` | المساعد الذكي + 6 اختصارات + الأقساط وحاسبة السداد + تقييم الخدمة |
| **الموظف** | `staff` | `admin` | جميع لوحات الإدارة، طابور المراجعة، تحليل التذاكر، قاعدة المعرفة، الأرباح، والسجل |

---

## 🧪 تشغيل الاختبارات الآلية (`23/23 Passed`)
```bash
python -m pytest tests/ -v
```
