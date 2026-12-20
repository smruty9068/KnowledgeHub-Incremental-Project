"""Unit tests for document loading, chunking, and metadata preservation (Day 32)."""

from pathlib import Path

import pytest
from langchain_core.documents import Document

from knowledgehub.ingestion.chunking import chunk_documents, chunk_recursive
from knowledgehub.ingestion.loaders import UnsupportedDocumentError, load_document
from knowledgehub.ingestion.metadata import enrich_and_validate_metadata


def test_recursive_chunking_preserves_metadata():
    doc = enrich_and_validate_metadata(
        Document(
            page_content=("Policy COMP-100 covers theft. " * 40).strip(),
            metadata={"source": "data/raw/policies/pol_auto_comprehensive_2025.txt", "filename": "pol_auto_comprehensive_2025.txt", "page": 1},
        )
    )
    chunks = chunk_recursive([doc], chunk_size=200, chunk_overlap=40)
    assert len(chunks) >= 2
    for idx, ch in enumerate(chunks):
        assert ch.metadata["filename"] == "pol_auto_comprehensive_2025.txt"
        assert ch.metadata["doc_type"] == "policy"
        assert ch.metadata["chunk_index"] == idx
        assert ch.metadata["chunk_id"]


def test_chunk_documents_dispatch():
    doc = enrich_and_validate_metadata(
        Document(
            page_content="Comprehensive coverage pays for hail damage. " * 15,
            metadata={"source": "data/raw/policies/pol_auto_comprehensive_2025.txt", "filename": "pol_auto_comprehensive_2025.txt", "page": 1},
        )
    )
    chunks = chunk_documents([doc], strategy="recursive", chunk_size=250, chunk_overlap=50)
    assert len(chunks) >= 2


def test_unsupported_file_fails_cleanly(tmp_path: Path):
    bad_file = tmp_path / "archive.zip"
    bad_file.write_bytes(b"PK\x03\x04")
    with pytest.raises(UnsupportedDocumentError):
        load_document(bad_file)
