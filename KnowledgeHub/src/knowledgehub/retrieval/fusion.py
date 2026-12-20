"""Simple Reciprocal Rank Fusion (RRF)."""

from knowledgehub.schemas.documents import RetrievalResult


def reciprocal_rank_fusion(ranked_lists: list[list[RetrievalResult]], k: int = 60, top_k: int | None = None) -> list[RetrievalResult]:
    scores: dict[str, float] = {}
    items: dict[str, RetrievalResult] = {}

    for results in ranked_lists:
        for rank, item in enumerate(results, start=1):
            scores[item.chunk_id] = scores.get(item.chunk_id, 0.0) + 1.0 / (k + rank)
            items[item.chunk_id] = item

    ordered = sorted(scores, key=lambda cid: scores[cid], reverse=True)[:top_k]
    return [
        RetrievalResult(chunk_id=cid, text=items[cid].text, score=scores[cid], metadata=items[cid].metadata, retriever="hybrid")
        for cid in ordered
    ]
