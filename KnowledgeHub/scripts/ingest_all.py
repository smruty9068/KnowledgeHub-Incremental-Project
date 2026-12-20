"""Ingest all raw documents into ChromaDB."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from knowledgehub.services.knowledge_service import KnowledgeService


def main() -> None:
    report = KnowledgeService().ingest_all()
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()



