"""Metadata normalisation."""

from pathlib import Path

from langchain_core.documents import Document


def enrich_and_validate_metadata(doc: Document) -> Document:
    meta = dict(doc.metadata or {})
    source = str(meta.get("source", "unknown"))
    folder = Path(source).parent.name.lower()
    doc_type = "policy" if "polic" in folder else "sop" if "sop" in folder else "historical_claim" if "claim" in folder else "unknown"
    role = next((l.split(":", 1)[1].strip().lower() for l in doc.page_content.splitlines()[:10] if l.lower().startswith("access role:")), "public")
    meta.update({
        "source": source,
        "filename": Path(source).name,
        "doc_type": meta.get("doc_type") or doc_type,
        "page": max(1, int(meta.get("page", 1))),
        "effective_date": meta.get("effective_date", "2025-01-01"),
        "access_role": meta.get("access_role") or role,
        "doc_id": meta.get("doc_id") or Path(source).stem,
    })
    return Document(page_content=doc.page_content, metadata=meta)


def normalize_metadata_batch(documents: list[Document]) -> list[Document]:
    return [enrich_and_validate_metadata(d) for d in documents]
