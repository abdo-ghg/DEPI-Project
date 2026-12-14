"""Tenant-isolated Hybrid RAG Indexer and Retriever powered by ChromaDB + TF-IDF (ODP-001, ODP-002)."""

from dataclasses import dataclass
import os
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET
import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
import numpy as np
import pdfplumber
from sklearn.feature_extraction.text import HashingVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import PROJECT_ROOT


@dataclass
class PolicyChunk:
    doc_id: str
    tenant_id: str
    section_ref: str
    text: str
    doc_type: str = "company_policy"


# Bilingual domain bridge for hybrid retrieval (Arabic <-> English)
_BILINGUAL_SYNONYMS: dict[str, str] = {
    "pending": "Pending معلقة معلّق انتظار تحديث الرصيد مسمعش مظهرش",
    "failed": "Failed غير ناجحة فشل خصم خُصم",
    "successful": "Successful ناجحة نجاح العملية",
    "early repayment": "السداد المبكر رسوم نسبة",
    "penalty": "رسوم السداد المبكر غرامة",
    "refund": "الاسترداد أهلية رجوع المبلغ",
    "installment": "الأقساط القسط خطة السداد العقد",
    "escalate": "تصعيد الشكاوى غضب ضائقة مالية",
    "قسط": "installment الأقساط دفع سداد",
    "مسمعش": "Pending معلقة لم يظهر تحديث الدفع 24 ساعة",
    "مظهرش": "Pending معلقة لم يظهر تحديث الدفع 24 ساعة",
    "طرق الدفع": "فوري إنستاباي بطاقة بنكية تحويل محافظ إلكترونية",
    # Product catalog bilingual bridges (AR <-> EN)
    "موبايل": "mobile smartphone phone samsung galaxy موبايل هاتف جوال سامسونج",
    "موبايلات": "mobile smartphone phone samsung galaxy موبايل هاتف جوال سامسونج",
    "سامسونج": "samsung galaxy smartphone mobile سامسونج",
    "لابتوب": "laptop notebook lenovo hp dell computer لابتوب كمبيوتر",
    "لاب توب": "laptop notebook lenovo hp dell computer لابتوب كمبيوتر",
    "سماعة": "headphones audio sony سماعة صوت",
    "سماعات": "headphones audio sony سماعة صوت",
    "تلفزيون": "tv smart tv lg television شاشة تلفزيون",
    "شاشة": "tv smart tv lg monitor شاشة تلفزيون",
    "قلاية": "airfryer philips kitchen appliance قلاية هوائية أجهزة منزلية",
    "أجهزة": "home appliances tv airfryer أجهزة منزلية",
    "laptop": "لابتوب لاب توب lenovo hp dell notebook",
    "phone": "موبايل موبايلات هاتف smartphone samsung",
    "samsung": "سامسونج galaxy smartphone",
}


class OfflineBilingualEmbeddingFunction(EmbeddingFunction[Documents]):
    """Deterministic 384-dim L2-normalized bilingual embedding for offline ChromaDB storage."""

    @staticmethod
    def name() -> str:
        return "offline_bilingual_hashing_384"

    def __init__(self) -> None:
        self._hv = HashingVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            n_features=384,
            alternate_sign=False,
            norm="l2",
        )

    def __call__(self, input: Documents) -> Embeddings:
        mat = self._hv.transform(list(input)).toarray()
        return mat.astype(np.float32).tolist()


def extract_text_from_file(file_path: Path, source_format: str) -> str:
    """Extract plain text from md, txt, docx, or pdf."""
    fmt = source_format.lower().lstrip(".")
    if fmt in ("md", "txt"):
        return file_path.read_text(encoding="utf-8")
    if fmt == "docx":
        with zipfile.ZipFile(file_path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paras = [
            "".join(t.text for t in p.findall(".//w:t", ns) if t.text).strip()
            for p in root.findall(".//w:p", ns)
        ]
        return "\n".join(p for p in paras if p)
    if fmt == "pdf":
        with pdfplumber.open(file_path) as pdf:
            return "\n\n".join(page.extract_text() or "" for page in pdf.pages)
    raise ValueError(f"Unsupported document format: {source_format}")


def _split_long_section(sec: str, max_chars: int = 800, overlap: int = 120) -> list[str]:
    """Split oversized sections into overlapping chunks for accurate RAG retrieval."""
    if len(sec) <= max_chars:
        return [sec]
    parts: list[str] = []
    start = 0
    while start < len(sec):
        end = min(start + max_chars, len(sec))
        parts.append(sec[start:end].strip())
        if end >= len(sec):
            break
        start = max(end - overlap, start + 1)
    return [p for p in parts if p]


def chunk_policy_text(text: str, doc_id: str, tenant_id: str, doc_type: str = "company_policy") -> list[PolicyChunk]:
    """Split text into section-level overlapping chunks, excluding non-rule sample-question lists."""
    sections = re.split(r"\n(?=## |\d+\.\s)", text)
    chunks: list[PolicyChunk] = []
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        first_line = sec.splitlines()[0].strip()
        if "أمثلة أسئلة" in first_line:
            continue
        if first_line.startswith("## ") or re.match(r"^\d+\.\s", first_line):
            for sub in _split_long_section(sec):
                chunks.append(
                    PolicyChunk(
                        doc_id=doc_id,
                        tenant_id=tenant_id,
                        section_ref=first_line,
                        text=sub,
                        doc_type=doc_type,
                    )
                )
    if not chunks and text.strip():
        for sub in _split_long_section(text.strip()):
            chunks.append(
                PolicyChunk(
                    doc_id=doc_id,
                    tenant_id=tenant_id,
                    section_ref="Document Body",
                    text=sub,
                    doc_type=doc_type,
                )
            )
    return chunks


class TenantRAGStore:
    """Per-tenant isolated Hybrid RAG store backed by ChromaDB (dense) + TF-IDF (sparse)."""

    def __init__(self, persist_dir: Path | None = None) -> None:
        self._collections: dict[str, list[PolicyChunk]] = {}
        self._vectorizers: dict[str, TfidfVectorizer] = {}
        self._matrices: dict[str, object] = {}
        self._embed_fn = OfflineBilingualEmbeddingFunction()

        use_ephemeral = bool(os.environ.get("PYTEST_CURRENT_TEST")) or persist_dir is None
        if use_ephemeral:
            self._chroma = chromadb.EphemeralClient()
        else:
            persist_dir.mkdir(parents=True, exist_ok=True)
            self._chroma = chromadb.PersistentClient(path=str(persist_dir))

    def _get_chroma_collection(self, tenant_id: str):
        safe_name = f"tenant_{re.sub(r'[^a-zA-Z0-9_-]', '_', tenant_id)}"[:60]
        return self._chroma.get_or_create_collection(
            name=safe_name,
            embedding_function=self._embed_fn,
            metadata={"hnsw:space": "cosine", "tenant_id": tenant_id},
        )

    def index_document(
        self,
        tenant_id: str,
        doc_id: str,
        file_path: Path,
        source_format: str,
        doc_type: str = "company_policy",
    ) -> int:
        raw_text = extract_text_from_file(file_path, source_format)
        if not raw_text.strip():
            raise ValueError("Document contains no extractable text.")
        new_chunks = chunk_policy_text(raw_text, doc_id=doc_id, tenant_id=tenant_id, doc_type=doc_type)

        # 1. Update in-memory sparse TF-IDF index
        existing = [c for c in self._collections.get(tenant_id, []) if c.doc_id != doc_id]
        existing.extend(new_chunks)
        self._collections[tenant_id] = existing

        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
        self._matrices[tenant_id] = vec.fit_transform([c.text for c in existing])
        self._vectorizers[tenant_id] = vec

        # 2. Upsert chunks into tenant-isolated ChromaDB collection
        col = self._get_chroma_collection(tenant_id)
        try:
            col.delete(where={"doc_id": doc_id})
        except Exception:
            pass
        if new_chunks:
            col.upsert(
                ids=[f"{doc_id}__chunk_{i}" for i in range(len(new_chunks))],
                documents=[c.text for c in new_chunks],
                metadatas=[
                    {
                        "doc_id": c.doc_id,
                        "tenant_id": c.tenant_id,
                        "section_ref": c.section_ref,
                        "doc_type": c.doc_type,
                    }
                    for c in new_chunks
                ],
            )
        return len(new_chunks)

    def search(self, tenant_id: str, query: str, top_k: int = 3) -> list[dict[str, object]]:
        """Hybrid retrieval combining ChromaDB vector similarity + TF-IDF sparse cosine similarity."""
        chunks = self._collections.get(tenant_id)
        if not chunks:
            return []

        expanded_query = query
        q_lower = query.lower()
        for eng, ar_terms in _BILINGUAL_SYNONYMS.items():
            if eng in q_lower:
                expanded_query = f"{expanded_query} {ar_terms}"

        # 1. Sparse TF-IDF scores
        vec = self._vectorizers[tenant_id]
        mat = self._matrices[tenant_id]
        q_vec = vec.transform([expanded_query])
        sparse_sims = cosine_similarity(q_vec, mat).flatten()

        # 2. Dense ChromaDB vector search
        chroma_scores: dict[tuple[str, str], float] = {}
        try:
            col = self._get_chroma_collection(tenant_id)
            n_res = min(max(top_k * 2, 4), len(chunks))
            res = col.query(query_texts=[expanded_query], n_results=n_res)
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            for doc_txt, meta, dist in zip(docs, metas, dists):
                sim = max(0.0, 1.0 - float(dist))
                key = (str(meta.get("doc_id", "")), str(doc_txt))
                chroma_scores[key] = max(chroma_scores.get(key, 0.0), sim)
        except Exception:
            pass

        # 3. Hybrid score fusion (60% TF-IDF + 40% ChromaDB vector similarity)
        scored: list[tuple[float, PolicyChunk]] = []
        for idx, c in enumerate(chunks):
            s_sparse = float(sparse_sims[idx])
            s_dense = chroma_scores.get((c.doc_id, c.text), 0.0)
            hybrid_score = 0.6 * s_sparse + 0.4 * s_dense
            if hybrid_score > 0.01:
                scored.append((hybrid_score, c))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, c in scored[:top_k]:
            results.append(
                {
                    "doc_id": c.doc_id,
                    "tenant_id": c.tenant_id,
                    "section_ref": c.section_ref,
                    "snippet": c.text,
                    "score": round(score, 4),
                    "retrieval_mode": "hybrid_chromadb_tfidf",
                }
            )
        return results


@dataclass
class ProductChunk:
    product_id: str
    tenant_id: str
    merchant_id: str
    category: str
    text: str


class ProductCatalogRAGStore:
    """Tenant-isolated Hybrid ChromaDB + TF-IDF index for Merchant Product Catalogs."""

    def __init__(self, persist_dir: Path | None = None) -> None:
        self._items: dict[str, dict[str, ProductChunk]] = {}
        self._vectorizers: dict[str, TfidfVectorizer] = {}
        self._matrices: dict[str, object] = {}
        self._ordered_ids: dict[str, list[str]] = {}
        self._embed_fn = OfflineBilingualEmbeddingFunction()

        use_ephemeral = bool(os.environ.get("PYTEST_CURRENT_TEST")) or persist_dir is None
        if use_ephemeral:
            self._chroma = chromadb.EphemeralClient()
        else:
            persist_dir.mkdir(parents=True, exist_ok=True)
            self._chroma = chromadb.PersistentClient(path=str(persist_dir))

    def _get_chroma_collection(self, tenant_id: str):
        safe_name = f"products_{re.sub(r'[^a-zA-Z0-9_-]', '_', tenant_id)}"[:60]
        return self._chroma.get_or_create_collection(
            name=safe_name,
            embedding_function=self._embed_fn,
            metadata={"hnsw:space": "cosine", "tenant_id": tenant_id},
        )

    def _rebuild_tfidf(self, tenant_id: str) -> None:
        items_map = self._items.get(tenant_id, {})
        if not items_map:
            self._ordered_ids[tenant_id] = []
            self._vectorizers.pop(tenant_id, None)
            self._matrices.pop(tenant_id, None)
            return
        ids = list(items_map.keys())
        texts = [items_map[pid].text for pid in ids]
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
        self._matrices[tenant_id] = vec.fit_transform(texts)
        self._vectorizers[tenant_id] = vec
        self._ordered_ids[tenant_id] = ids

    def upsert_product(
        self,
        *,
        tenant_id: str,
        product_id: str,
        merchant_id: str,
        title: str,
        description: str,
        category: str,
        key_selling_points: str = "",
        target_audience: str = "",
        rebuild_tfidf: bool = True,
    ) -> None:
        text = " | ".join(
            part.strip()
            for part in [title, category, description, key_selling_points, target_audience]
            if part and part.strip()
        )
        chunk = ProductChunk(
            product_id=product_id,
            tenant_id=tenant_id,
            merchant_id=merchant_id,
            category=category,
            text=text,
        )
        self._items.setdefault(tenant_id, {})[product_id] = chunk
        if rebuild_tfidf:
            self._rebuild_tfidf(tenant_id)
        try:
            col = self._get_chroma_collection(tenant_id)
            col.upsert(
                ids=[product_id],
                documents=[text],
                metadatas=[
                    {
                        "product_id": product_id,
                        "tenant_id": tenant_id,
                        "merchant_id": merchant_id,
                        "category": category,
                    }
                ],
            )
        except Exception:
            pass

    def remove_product(self, tenant_id: str, product_id: str) -> None:
        if tenant_id in self._items:
            self._items[tenant_id].pop(product_id, None)
            self._rebuild_tfidf(tenant_id)
        try:
            col = self._get_chroma_collection(tenant_id)
            col.delete(ids=[product_id])
        except Exception:
            pass

    def sync_from_db(self, products: list[object]) -> int:
        """Index a batch of SQLAlchemy Product rows grouped by tenant_id."""
        touched_tenants: set[str] = set()
        for p in products:
            tid = getattr(p, "tenant_id")
            touched_tenants.add(tid)
            self.upsert_product(
                tenant_id=tid,
                product_id=getattr(p, "product_id"),
                merchant_id=getattr(p, "merchant_id"),
                title=getattr(p, "title"),
                description=getattr(p, "description", ""),
                category=getattr(p, "category", ""),
                key_selling_points=getattr(p, "key_selling_points", ""),
                target_audience=getattr(p, "target_audience", ""),
                rebuild_tfidf=False,
            )
        for tid in touched_tenants:
            self._rebuild_tfidf(tid)
        return len(products)

    def search(self, tenant_id: str, query: str, top_k: int = 10) -> list[tuple[str, float]]:
        """Return list of (product_id, hybrid_score) scoped strictly to tenant_id."""
        items_map = self._items.get(tenant_id)
        if not items_map or not query.strip():
            return []

        expanded = query
        q_low = query.lower()
        for term, syn in _BILINGUAL_SYNONYMS.items():
            if term in q_low:
                expanded = f"{expanded} {syn}"

        ids = self._ordered_ids.get(tenant_id, [])
        sparse_scores: dict[str, float] = {}
        if ids and tenant_id in self._vectorizers:
            q_vec = self._vectorizers[tenant_id].transform([expanded])
            sims = cosine_similarity(q_vec, self._matrices[tenant_id]).flatten()
            for pid, s in zip(ids, sims):
                sparse_scores[pid] = float(s)

        dense_scores: dict[str, float] = {}
        try:
            col = self._get_chroma_collection(tenant_id)
            n_res = min(max(top_k * 2, 6), len(items_map))
            res = col.query(query_texts=[expanded], n_results=n_res)
            res_ids = (res.get("ids") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            for pid, dist in zip(res_ids, dists):
                dense_scores[str(pid)] = max(0.0, 1.0 - float(dist))
        except Exception:
            pass

        scored: list[tuple[str, float]] = []
        for pid in items_map:
            score = 0.6 * sparse_scores.get(pid, 0.0) + 0.4 * dense_scores.get(pid, 0.0)
            if score > 0.02:
                scored.append((pid, round(score, 4)))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]


_CHROMA_PERSIST_DIR = PROJECT_ROOT / "chroma_db"
rag_store = TenantRAGStore(persist_dir=_CHROMA_PERSIST_DIR)
product_rag_store = ProductCatalogRAGStore(persist_dir=_CHROMA_PERSIST_DIR)
