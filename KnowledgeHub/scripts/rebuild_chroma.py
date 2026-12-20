"""Rebuild the persistent ChromaDB collection from scratch."""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from knowledgehub.config.settings import get_settings
from knowledgehub.services.knowledge_service import KnowledgeService


def main() -> None:
    settings = get_settings()
    if settings.chroma_dir.exists():
        for child in settings.chroma_dir.iterdir():
            if child.name == ".gitkeep":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    report = KnowledgeService().ingest_all()
    print("Rebuilt ChromaDB:")
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
