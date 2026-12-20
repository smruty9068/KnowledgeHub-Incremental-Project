"""Text cleanup utilities."""

from langchain_core.documents import Document


def normalize_text(text: str) -> str:
    return " ".join(text.split())


def normalize_documents(documents: list[Document]) -> list[Document]:
    return [Document(page_content=" ".join(d.page_content.split()), metadata=dict(d.metadata)) for d in documents]
