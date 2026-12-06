"""Database session management and demo CSV seeding."""

import csv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.config import DATABASE_URL, DATA_DIR
from src.db.models import Base, CustomerFeedback, MarketData, Transaction

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def seed_demo_data(db: Session) -> None:
    """Idempotently seed 03_mock_transactions.csv and 05_demo_market_data.csv for TEN-DEMO-01."""
    if db.query(Transaction).count() == 0:
        tx_path = DATA_DIR / "03_mock_transactions.csv"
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
        mkt_path = DATA_DIR / "05_demo_market_data.csv"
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
    db.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
