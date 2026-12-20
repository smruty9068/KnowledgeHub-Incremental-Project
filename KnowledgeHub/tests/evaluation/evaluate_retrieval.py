"""Retrieval evaluation runner (Recall@K and MRR) against rag_golden_questions.json (Day 33/40)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from knowledgehub.config.settings import get_settings
from knowledgehub.services.knowledge_service import KnowledgeService


def evaluate_retrieval(top_k: int = 5) -> dict[str, float]:
    settings = get_settings()
    service = KnowledgeService(allow_offline_fallback=True)
    service.ingest_all()

    golden = json.loads((settings.data_dir / "evaluation" / "rag_golden_questions.json").read_text(encoding="utf-8"))
    answerable = [q for q in golden if q.get("answerable", True)]

    hits = 0
    mrr_sum = 0.0
    for item in answerable:
        results, _ = service.retriever.retrieve(item["question"], top_k=top_k, mode="hybrid", role="adjuster")
        sources = [r.metadata.get("filename", "") for r in results]
        expected = set(item["expected_sources"])
        if any(s in expected for s in sources):
            hits += 1
        for rank, src in enumerate(sources, start=1):
            if src in expected:
                mrr_sum += 1.0 / rank
                break

    total = max(1, len(answerable))
    return {
        f"recall@{top_k}": round(hits / total, 4),
        "mrr": round(mrr_sum / total, 4),
        "questions_evaluated": total,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate_retrieval(), indent=2))
