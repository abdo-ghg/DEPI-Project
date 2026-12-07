"""Application startup bootstrap: DB schema creation, demo seeding, and RAG re-indexing."""

from contextlib import asynccontextmanager
import os
import shutil

from fastapi import FastAPI
from sqlalchemy.orm import Session

from src.config import KB_DIR, UPLOADS_DIR
from src.db.models import KnowledgeDocument
from src.db.session import SessionLocal, init_db, seed_demo_data
from src.rag.indexer import rag_store


def reload_rag_from_db(db: Session) -> None:
    """Re-index persisted KnowledgeDocument files into the RAG store on startup, seeding default policies if empty."""
    docs = db.query(KnowledgeDocument).filter(KnowledgeDocument.status == "INDEXED").all()
    for doc in docs:
        file_path = UPLOADS_DIR / doc.tenant_id / f"{doc.id}.{doc.source_format}"
        if file_path.exists():
            try:
                rag_store.index_document(
                    tenant_id=doc.tenant_id,
                    doc_id=doc.id,
                    file_path=file_path,
                    source_format=doc.source_format,
                    doc_type=doc.doc_type,
                )
            except Exception:
                pass

    has_demo_doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.tenant_id == "TEN-DEMO-01").count() > 0
    default_policy = KB_DIR / "02_comprehensive_company_policies.md"
    if not has_demo_doc and default_policy.exists():
        try:
            doc_id = "DOC-DEFAULT-POLICY"
            upload_dir = UPLOADS_DIR / "TEN-DEMO-01"
            upload_dir.mkdir(parents=True, exist_ok=True)
            dest = upload_dir / f"{doc_id}.md"
            shutil.copy2(default_policy, dest)
            chunks = rag_store.index_document(
                tenant_id="TEN-DEMO-01",
                doc_id=doc_id,
                file_path=dest,
                source_format="md",
                doc_type="company_policy",
            )
            db.add(
                KnowledgeDocument(
                    id=doc_id,
                    tenant_id="TEN-DEMO-01",
                    title="02_comprehensive_company_policies.md",
                    doc_type="company_policy",
                    source_format="md",
                    indexed_chunks=chunks,
                    status="INDEXED",
                )
            )
            db.commit()
        except Exception:
            pass


def bootstrap_db() -> None:
    """Initialize SQLite/SQLAlchemy tables, seed demo rows, and reload persisted RAG documents."""
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data(db)
        reload_rag_from_db(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Run startup bootstrap when running the ASGI server (skipped under pytest/explicit skip)."""
    if not os.environ.get("PYTEST_CURRENT_TEST") and not os.environ.get("FINTECH_SKIP_BOOTSTRAP"):
        bootstrap_db()
    yield
