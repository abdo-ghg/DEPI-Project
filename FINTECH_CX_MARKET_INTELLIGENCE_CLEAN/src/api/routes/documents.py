"""Knowledge base document upload and listing endpoints (Tenant-isolated RAG)."""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from src.db.models import KnowledgeDocument
from src.db.session import get_db
from src.security.auth import AuthContext, require_staff, resolve_auth_context
from src.services.documents import ingest_document_bytes

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("")
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="company_policy"),
    auth: AuthContext = Depends(require_staff),
    db: Session = Depends(get_db),
):
    content = await file.read()
    return ingest_document_bytes(
        filename=file.filename or "doc.md",
        content=content,
        doc_type=doc_type,
        auth=auth,
        db=db,
    )


@router.get("")
def list_documents(
    auth: AuthContext = Depends(resolve_auth_context),
    db: Session = Depends(get_db),
):
    """List indexed knowledge documents scoped strictly to the authenticated tenant."""
    docs = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.tenant_id == auth.tenant_id)
        .order_by(KnowledgeDocument.created_at.desc())
        .all()
    )
    return {
        "tenant_id": auth.tenant_id,
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "doc_type": d.doc_type,
                "source_format": d.source_format,
                "indexed_chunks": d.indexed_chunks,
                "status": d.status,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ],
    }
