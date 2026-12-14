"""Database session management and demo CSV seeding."""

import csv
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.config import DATABASE_URL, DATA_DIR
from src.db.models import (
    Base,
    CustomerFeedback,
    CustomerProfile,
    MarketData,
    Merchant,
    Offer,
    Product,
    Transaction,
)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def seed_demo_data(db: Session) -> None:
    """Idempotently seed 03_mock_transactions.csv and 05_demo_market_data.csv for TEN-DEMO-01."""
    if db.query(Transaction).count() == 0:
        tx_path = DATA_DIR / "mock_transactions.csv"
        if tx_path.exists():
            with open(tx_path, "r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    db.add(
                        Transaction(
                            transaction_id=row["transaction_id"],
                            tenant_id="TEN-DEMO-01",
                            customer_id=row["customer_id"],
                            amount_egp=float(row["amount_egp"]),
                            status=row["status"],
                            transaction_date=row["transaction_date"],
                            installment_number=int(row["installment_number"]),
                            total_installments=int(row["total_installments"]),
                        )
                    )

    if db.query(MarketData).count() == 0:
        mkt_path = DATA_DIR / "demo_market_data.csv"
        if mkt_path.exists():
            with open(mkt_path, "r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    db.add(
                        MarketData(
                            tenant_id="TEN-DEMO-01",
                            source_name=row["source_name"],
                            product=row["product"],
                            rate_percent=float(row["rate_percent"]),
                            fee_egp=float(row["fee_egp"]),
                            captured_at=row["captured_at"],
                            source_url=row["source_url"],
                            is_live_data=row["is_live_data"].strip().lower() == "true",
                        )
                    )

    if db.query(CustomerFeedback).count() == 0:
        demo_reviews = [
            ("FDB-001", "CUS-001", 5, "سرعة الرد", "الشات الذكي رد عليا فورًا وشرح لي خطوات الدفع بإنستاباي بوضوح.", "positive"),
            ("FDB-002", "CUS-002", 4, "دقة الحل", "الرد على مشكلة تأخر ظهور القسط كان مفيد جدًا ووضح لي فترة الـ 24 ساعة.", "positive"),
            ("FDB-003", "CUS-003", 2, "خدمة العملاء", "حصلت مشكلة خصم في معاملة فاشلة، والرد تأخر شوية لحد ما الموظف راجعها.", "negative"),
            ("FDB-004", "CUS-004", 5, "سهولة الاستخدام", "الاختصارات الجاهزة في الشات وفرت عليا وقت كبير جدًا بدل الكتابة.", "positive"),
            ("FDB-005", "CUS-005", 4, "وضوح السياسات", "معلومات السداد المبكر وفترة السماح واضحة ومباشرة.", "positive"),
            ("FDB-006", "CUS-006", 3, "دقة الحل", "كنت محتاج أعرف تفاصيل جدول الأقساط مباشرة بدون انتظار المراجعة.", "neutral"),
            ("FDB-007", "CUS-007", 5, "خدمة العملاء", "أفضل منصة تمويل جربتها، المتابعة والشفافية ممتازة.", "positive"),
            ("FDB-008", "CUS-008", 4, "سرعة الرد", "تجربة سلسة جدًا والردود بالعربي مفهومة واحترافية.", "positive"),
            ("FDB-009", "CUS-009", 1, "دقة الحل", "الدفعة فضلت Pending أكتر من يومين قبل التحديث.", "negative"),
            ("FDB-010", "CUS-010", 5, "سهولة الاستخدام", "الاستعلام عن المعاملة برقم TX سهل وسريع جدًا.", "positive"),
        ]
        for fid, cid, rating, aspect, comment, sent in demo_reviews:
            db.add(
                CustomerFeedback(
                    id=fid,
                    tenant_id="TEN-DEMO-01",
                    customer_id=cid,
                    actor_id=f"USR-{cid}",
                    rating=rating,
                    service_aspect=aspect,
                    comment=comment,
                    sentiment_label=sent,
                )
            )

    # Seed Customer Profiles (server-side buying power)
    if db.query(CustomerProfile).count() == 0:
        db.add_all(
            [
                CustomerProfile(
                    customer_id="CUS-001",
                    tenant_id="TEN-DEMO-01",
                    full_name="أحمد حسن (CUS-001)",
                    credit_limit_egp="25000.00",
                    available_credit_limit_egp="18000.00",
                ),
                CustomerProfile(
                    customer_id="CUS-002",
                    tenant_id="TEN-DEMO-01",
                    full_name="سارة محمود (CUS-002)",
                    credit_limit_egp="10000.00",
                    available_credit_limit_egp="5000.00",
                ),
                CustomerProfile(
                    customer_id="CUS-T2-001",
                    tenant_id="TEN-DEMO-02",
                    full_name="Tenant 2 Customer",
                    credit_limit_egp="30000.00",
                    available_credit_limit_egp="20000.00",
                ),
            ]
        )

    # Seed Merchants
    if db.query(Merchant).count() == 0:
        db.add_all(
            [
                Merchant(
                    merchant_id="MER-TECH-01",
                    tenant_id="TEN-DEMO-01",
                    name="CairoTech Electronics",
                    webhook_secret="whsec_cairotech_demo_01",
                ),
                Merchant(
                    merchant_id="MER-HOME-01",
                    tenant_id="TEN-DEMO-01",
                    name="NileHome Appliances",
                    webhook_secret="whsec_nilehome_demo_01",
                ),
                Merchant(
                    merchant_id="MER-T2-01",
                    tenant_id="TEN-DEMO-02",
                    name="DeltaStore Tenant 2",
                    webhook_secret="whsec_deltastore_t2_01",
                ),
            ]
        )

    # Seed Products
    if db.query(Product).count() == 0:
        demo_products = [
            Product(
                product_id="PRD-SAM-A55",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="SAM-A55-256",
                title="Samsung Galaxy A55 5G (256GB)",
                description="موبايل سامسونج جالاكسي A55 بشاشة Super AMOLED 120Hz وكاميرا 50MP ومقاومة ماء IP67.",
                category="Smartphones",
                price_egp="14400.00",
                stock_qty=18,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/1D1D1F/F6F2EA?text=Samsung+Galaxy+A55",
                key_selling_points="شاشة Super AMOLED 120Hz، بطارية 5000mAh تدوم يومين، ضمان محلي سنة",
                target_audience="محبو التصوير والاستخدام اليومي المكثف",
            ),
            Product(
                product_id="PRD-SAM-S24",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="SAM-S24FE-256",
                title="Samsung Galaxy S24 FE 5G",
                description="موبايل سامسونج S24 FE بأداء فلاجشيب وذكاء اصطناعي Galaxy AI وشحن سريع.",
                category="Smartphones",
                price_egp="24000.00",
                stock_qty=7,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/5B3FD9/F6F2EA?text=Samsung+S24+FE",
                key_selling_points="ميزات Galaxy AI، كاميرا احترافية، شاشة Dynamic AMOLED 2X",
                target_audience="المستخدمون الباحثون عن أداء فلاجشيب بسعر متوسط",
            ),
            Product(
                product_id="PRD-LEN-IP3",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="LEN-IP3-I5",
                title="Lenovo IdeaPad Slim 3 Laptop (Core i5, 16GB, 512GB SSD)",
                description="لابتوب لينوفو مثالي للدراسة والعمل اليومي بمعالج Intel Core i5 الجيل 13 ورام 16 جيجا.",
                category="Laptops",
                price_egp="14500.00",
                stock_qty=12,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/262626/F8D949?text=Lenovo+IdeaPad+3",
                key_selling_points="وزن خفيف 1.6 كجم، هارد SSD فائق السرعة 512GB، بطارية 8 ساعات",
                target_audience="طلاب الجامعات والموظفون والعمل عن بُعد",
            ),
            Product(
                product_id="PRD-HP-15",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="HP-15-R5",
                title="HP 15 Ryzen 5 Laptop (8GB, 512GB SSD)",
                description="لابتوب HP 15 اقتصادي وموثوق للمهام اليومية والأوفيس والبرمجة المبتدئة.",
                category="Laptops",
                price_egp="12000.00",
                stock_qty=9,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/1D1D1F/D9C8FF?text=HP+15+Ryzen+5",
                key_selling_points="سعر اقتصادي ممتاز، شاشة FHD مضادة للتوهج، شحن سريع 50% في 45 دقيقة",
                target_audience="الطلاب وأصحاب الميزانية الاقتصادية",
            ),
            Product(
                product_id="PRD-DELL-XPS",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="DELL-INS-I7",
                title="Dell Inspiron 15 Pro Laptop (Core i7, 16GB)",
                description="لابتوب ديل قوي للمبرمجين والمصممين بمعالج Core i7 وشاشة عالية الدقة.",
                category="Laptops",
                price_egp="22500.00",
                stock_qty=4,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/2D1B69/F6F2EA?text=Dell+Inspiron+Pro",
                key_selling_points="معالج Core i7 للأعمال الثقيلة، هيكل معدني متين، تبريد مزدوج",
                target_audience="المهندسون والمصممون وصناع المحتوى",
            ),
            Product(
                product_id="PRD-SONY-XM5",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="SONY-WH1000XM5",
                title="Sony WH-1000XM5 Noise Cancelling Headphones",
                description="سماعة سوني لاسلكية بعزل ضوضاء رائد عالميًا وبطارية 30 ساعة.",
                category="Audio",
                price_egp="9600.00",
                stock_qty=15,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/1D1D1F/F6F2EA?text=Sony+WH-1000XM5",
                key_selling_points="عزل ضوضاء ذكي بـ 8 ميكروفونات، راحة فائقة للسفر والعمل",
                target_audience="المسافرون ومحبو الصوت النقي والعمل المكتبي",
            ),
            Product(
                product_id="PRD-LG-TV55",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-HOME-01",
                sku="LG-UHD-55",
                title="LG 55-Inch 4K UHD Smart TV",
                description="تلفزيون LG سمارت 55 بوصة بدقة 4K ومعالج α5 AI وتطبيقات البث المباشر.",
                category="Home Appliances",
                price_egp="16800.00",
                stock_qty=6,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/3B2F63/F8D949?text=LG+55+4K+TV",
                key_selling_points="صورة 4K فائقة الوضوح، ريموت ماجيك ذكي، ضمان الوكيل سنتين",
                target_audience="الأسر والعرسان الجدد",
            ),
            Product(
                product_id="PRD-PHIL-AF",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-HOME-01",
                sku="PHIL-AF-6L",
                title="Philips Essential Airfryer XL (6.2L)",
                description="قلاية هوائية فيليبس XL سعة 6.2 لتر لطهي صحي بدهون أقل 90%.",
                category="Home Appliances",
                price_egp="6000.00",
                stock_qty=22,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/1D1D1F/F8D949?text=Philips+Airfryer+XL",
                key_selling_points="تقنية Rapid Air، سعة عائلية، سهلة التنظيف في غسالة الأطباق",
                target_audience="الأسر ومحبو الأكل الصحي",
            ),
            Product(
                product_id="PRD-OOS-DEMO",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                sku="IPH-16-OOS",
                title="iPhone 16 Pro (Out of Stock)",
                description="غير متوفر حاليًا في المخزون.",
                category="Smartphones",
                price_egp="45000.00",
                stock_qty=0,
                status="OUT_OF_STOCK",
                image_url="https://placehold.co/480x320/666666/FFFFFF?text=Out+Of+Stock",
                key_selling_points="نفذت الكمية",
                target_audience="عملاء الفئة العليا",
            ),
            Product(
                product_id="PRD-T2-ONLY",
                tenant_id="TEN-DEMO-02",
                merchant_id="MER-T2-01",
                sku="T2-LAP-01",
                title="Tenant 2 Exclusive Laptop",
                description="Exclusive product for TEN-DEMO-02 isolation testing.",
                category="Laptops",
                price_egp="11000.00",
                stock_qty=5,
                status="ACTIVE",
                image_url="https://placehold.co/480x320/1D1D1F/FFFFFF?text=Tenant2+Laptop",
                key_selling_points="Tenant 2 isolated catalog item",
                target_audience="TEN-DEMO-02 customers",
            ),
        ]
        db.add_all(demo_products)

    # Seed Offers (Active, Scheduled, Expired)
    if db.query(Offer).count() == 0:
        now = datetime.now(timezone.utc)
        demo_offers = [
            Offer(
                offer_id="OFF-SAM-0PCT",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                product_id="PRD-SAM-A55",
                title="0% Interest for 12 Months on Samsung Galaxy A55",
                offer_type="zero_interest_bnpl",
                discount_value="0.00",
                bnpl_months=12,
                promo_code=None,
                starts_at=now - timedelta(days=5),
                ends_at=now + timedelta(days=10),
            ),
            Offer(
                offer_id="OFF-LEN-10PCT",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                product_id="PRD-LEN-IP3",
                title="10% Instant Discount on Lenovo IdeaPad Slim 3",
                offer_type="percentage_discount",
                discount_value="10.00",
                bnpl_months=None,
                promo_code="LENOVO10",
                starts_at=now - timedelta(days=3),
                ends_at=now + timedelta(days=7),
            ),
            Offer(
                offer_id="OFF-HOME-0PCT",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-HOME-01",
                product_id=None,  # Merchant-wide 0% BNPL for NileHome
                title="0% Interest 6 Months across NileHome Appliances",
                offer_type="zero_interest_bnpl",
                discount_value="0.00",
                bnpl_months=6,
                promo_code=None,
                starts_at=now - timedelta(days=2),
                ends_at=now + timedelta(days=14),
            ),
            Offer(
                offer_id="OFF-EXPIRED-01",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                product_id="PRD-HP-15",
                title="Expired 25% Flash Sale (Do Not Apply)",
                offer_type="percentage_discount",
                discount_value="25.00",
                bnpl_months=None,
                promo_code="OLD25",
                starts_at=now - timedelta(days=30),
                ends_at=now - timedelta(days=1),
            ),
            Offer(
                offer_id="OFF-FUTURE-01",
                tenant_id="TEN-DEMO-01",
                merchant_id="MER-TECH-01",
                product_id="PRD-SONY-XM5",
                title="Upcoming New Year 15% Off (Scheduled)",
                offer_type="percentage_discount",
                discount_value="15.00",
                bnpl_months=None,
                promo_code="NY15",
                starts_at=now + timedelta(days=5),
                ends_at=now + timedelta(days=20),
            ),
        ]
        db.add_all(demo_offers)

    db.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
