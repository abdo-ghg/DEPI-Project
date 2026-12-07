"""Tenant-scoped knowledge document validation, storage, and RAG indexing service."""

from __future__ import annotations

from pathlib import Path
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.config import UPLOADS_DIR
from src.db.models import AuditLog, KnowledgeDocument
from src.rag.indexer import rag_store
from src.security.auth import AuthContext


def ingest_document_bytes(
    *,
    filename: str,
    content: bytes,
    doc_type: str,
    auth: AuthContext,
    db: Session,
) -> dict[str, object]:
    """Validate, store, index, and audit a tenant-scoped knowledge document."""
    ext = Path(filename or "doc.md").suffix.lower().lstrip(".")
    if ext not in ("md", "docx", "pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "UNSUPPORTED_FORMAT", "message": f"Unsupported format: {ext}"},
        )

    doc_id = f"DOC-{uuid.uuid4().hex[:8].upper()}"
    upload_dir = UPLOADS_DIR / auth.tenant_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{doc_id}.{ext}"
    dest.write_bytes(content)

    try:
        chunk_count = rag_store.index_document(
            tenant_id=auth.tenant_id,
            doc_id=doc_id,
            file_path=dest,
            source_format=ext,
            doc_type=doc_type,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_OR_CORRUPT_DOCUMENT", "message": str(exc)},
        ) from exc

    doc_row = KnowledgeDocument(
        id=doc_id,
        tenant_id=auth.tenant_id,
        title=filename or doc_id,
        doc_type=doc_type,
        source_format=ext,
        indexed_chunks=chunk_count,
        status="INDEXED",
    )
    db.add(doc_row)
    db.add(
        AuditLog(
            tenant_id=auth.tenant_id,
            actor_id=auth.user_id,
            action="DOCUMENT_INDEXED",
            target_id=doc_id,
            details=f"chunks={chunk_count}",
        )
    )
    db.commit()
    return {
        "tenant_id": auth.tenant_id,
        "doc_id": doc_id,
        "indexed_chunks": chunk_count,
        "status": "INDEXED",
    }
