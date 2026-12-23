"""Run `python -m rag.retrieval \"What is the return window?\"`."""

import argparse
from pathlib import Path

from qdrant_client import QdrantClient

from rag import COLLECTION, INDEX_PATH
from rag.embeddings import embed


class Retriever:
    """Keep one instance open for repeated queries; close it before ingestion."""

    def __init__(self, index_path: Path = INDEX_PATH):
        if not index_path.exists():
            raise RuntimeError("Knowledge index missing. Run: python -m rag.ingestion")
        self.client = QdrantClient(path=str(index_path))
        if not self.client.collection_exists(COLLECTION):
            self.close()
            raise RuntimeError("Knowledge collection missing. Run: python -m rag.ingestion")

    def retrieve(self, query: str, top_k: int = 3) -> list[dict]:
        """Return relevant text, source, section and cosine score (not confidence)."""
        if not query.strip():
            raise ValueError("Query must not be blank.")
        if top_k < 1:
            raise ValueError("top_k must be at least 1.")
        hits = self.client.query_points(
            COLLECTION, query=embed([query])[0].tolist(), limit=top_k,
            with_payload=True, with_vectors=False,
        ).points
        return [{"text": hit.payload["text"], "source": hit.payload["source"],
                 "section": hit.payload["section"], "score": hit.score} for hit in hits]

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search the local NovaTech knowledge base")
    parser.add_argument("query")
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    with Retriever() as retriever:
        for rank, result in enumerate(retriever.retrieve(args.query, args.top_k), 1):
            print(f"\n{rank}. {result['source']} / {result['section']} (score={result['score']:.3f})")
            print(result["text"])
