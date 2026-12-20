"""Chunking with LangChain RecursiveCharacterTextSplitter."""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_recursive(documents: list[Document], chunk_size: int = 600, chunk_overlap: int = 100) -> list[Document]:
    """Split documents and assign chunk_index / chunk_id."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap, length_function=len)
    chunks = splitter.split_documents(documents)
    for idx, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = idx
        chunk.metadata["chunk_id"] = f"{chunk.metadata.get('filename', 'doc')}::p{chunk.metadata.get('page', 1)}::c{idx}"
    return chunks

def chunk_documents(documents: list[Document], strategy: str = "recursive", chunk_size: int = 600, chunk_overlap: int = 100) -> list[Document]:
    return chunk_recursive(documents, chunk_size=350 if strategy == "semantic" else chunk_size, chunk_overlap=0 if strategy == "semantic" else chunk_overlap)
