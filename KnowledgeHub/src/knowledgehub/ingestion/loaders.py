"""Load PDF and TXT documents using LangChain loaders."""

from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document


class UnsupportedDocumentError(ValueError):
    """Raised when a file extension is not supported."""

def load_document(file_path: str | Path) -> list[Document]:
    """Load a single PDF or TXT file with LangChain."""
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return PyPDFLoader(str(path)).load()
    if ext == ".txt":
        return TextLoader(str(path), encoding="utf-8").load()
    raise UnsupportedDocumentError(f"Unsupported file type: {ext}")

def load_directory(directory: str | Path) -> list[Document]:
    """Load all TXT and PDF files from a directory using DirectoryLoader."""
    root = str(directory)
    txt_docs = DirectoryLoader(root, glob="**/*.txt", loader_cls=TextLoader, loader_kwargs={"encoding": "utf-8"}).load()
    pdf_docs = DirectoryLoader(root, glob="**/*.pdf", loader_cls=PyPDFLoader).load()
    return txt_docs + pdf_docs
