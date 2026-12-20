"""Integration test for persistent ChromaDB indexing, reopening, and hybrid retrieval (Days 32–34)."""

from pathlib import Path

from langchain_core.embeddings import FakeEmbeddings

from knowledgehub.config.settings import get_settings
from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.indexer import ChromaIndexer
from knowledgehub.ingestion.loaders import load_directory
from knowledgehub.ingestion.metadata import normalize_metadata_batch
from knowledgehub.ingestion.normalizer import normalize_documents
from knowledgehub.retrieval.retriever import UnifiedRetriever


def test_chroma_persist_reopen_and_hybrid_retrieval(tmp_path: Path):
    settings = get_settings()
    docs = normalize_metadata_batch(normalize_documents(load_directory(settings.raw_data_dir)))
    chunks = chunk_documents(docs, strategy="recursive", chunk_size=500, chunk_overlap=80)

    emb = FakeEmbeddings(size=64)
    indexer = ChromaIndexer(persist_directory=tmp_path, collection_name="test_kh", embedding_provider=emb)
    assert indexer.index_chunks(chunks) == len(chunks)

    reopened = ChromaIndexer(persist_directory=tmp_path, collection_name="test_kh", embedding_provider=emb)
    retriever = UnifiedRetriever(indexer=reopened)

    results, _ = retriever.retrieve("POL-001 deductible", top_k=3, mode="hybrid", role="public")
    assert len(results) > 0
    assert all(r.metadata.get("access_role") == "public" for r in results)
