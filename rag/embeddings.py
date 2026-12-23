"""One cached CPU embedding model per Python process."""

from functools import lru_cache

from sentence_transformers import SentenceTransformer

from rag import PROJECT_ROOT

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(
        MODEL_NAME,
        device="cpu",
        cache_folder=str(PROJECT_ROOT / ".models" / "embeddings"),
    )


def embed(texts: list[str]):
    """Use identical normalized embeddings for documents and queries."""
    return get_model().encode(
        texts, batch_size=8, normalize_embeddings=True, show_progress_bar=False
    )
