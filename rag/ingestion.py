"""Run `python -m rag.ingestion` after editing the Markdown knowledge base."""

import re
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from rag import COLLECTION, INDEX_PATH, KNOWLEDGE_DIR
from rag.embeddings import MODEL_NAME, embed, get_model


def chunk_document(path: Path) -> list[dict[str, str]]:
    """Split at Markdown headings, then paragraphs/sentences if needed.

    Every chunk repeats its document title and section heading. Token counts
    include this context and special tokens to avoid MiniLM truncation.
    """
    model = get_model()
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        return []
    sections = re.split(r"(?m)^#{1,6} ", content)
    title = path.stem.replace("_", " ")
    chunks = []
    for section_index, section in enumerate(sections):
        if not section.strip():
            continue
        heading, _, body = section.partition("\n")
        if content.startswith("# ") and section_index == 1:
            title = heading.strip()
        prefix = title if heading.strip() == title else f"{title}\n{heading.strip()}"

        def fits(text: str) -> bool:
            return len(model.tokenizer.encode(text, truncation=False)) <= model.max_seq_length

        if not fits(prefix):
            raise ValueError(f"Heading is too long in {path.name}: {heading}")
        # Prefer paragraph boundaries, then sentence boundaries for long paragraphs.
        units = []
        for paragraph in re.split(r"\n\s*\n", body.strip()):
            if not paragraph:
                continue
            if fits(f"{prefix}\n\n{paragraph}"):
                units.append(paragraph)
            else:
                units.extend(re.split(r"(?<=[.!?])\s+", paragraph))
        current = ""

        def save():
            if current:
                chunks.append({"source": path.name, "section": heading.strip(),
                               "text": f"{prefix}\n\n{current}"})

        for unit in units:
            # An unusually long sentence is split at whitespace as a last resort.
            pieces = [unit] if fits(f"{prefix}\n\n{unit}") else unit.split()
            for piece in pieces:
                separator = "\n\n" if len(pieces) == 1 else " "
                candidate = f"{current}{separator}{piece}".strip()
                if not fits(f"{prefix}\n\n{candidate}"):
                    save()
                    current = piece
                    if not fits(f"{prefix}\n\n{current}"):
                        raise ValueError(f"An unbroken word is too long in {path.name}")
                else:
                    current = candidate
        save()
    return chunks


def ingest(knowledge_dir: Path = KNOWLEDGE_DIR, index_path: Path = INDEX_PATH) -> int:
    """Rebuild this small collection, removing stale chunks and duplicates.

    Read and embed everything before replacing the existing collection. Close
    other clients first: embedded Qdrant permits only one process per directory.
    """
    paths = sorted(knowledge_dir.glob("*.md"))
    chunks = [chunk for path in paths for chunk in chunk_document(path)]
    if not chunks:
        raise ValueError(f"No nonempty Markdown sections found in {knowledge_dir}")
    vectors = embed([chunk["text"] for chunk in chunks])
    points = [models.PointStruct(
        id=str(uuid5(NAMESPACE_URL, f"{chunk['source']}\n{chunk['section']}\n{i}")),
        vector=vector.tolist(), payload={**chunk, "embedding_model": MODEL_NAME},
    ) for i, (chunk, vector) in enumerate(zip(chunks, vectors))]
    index_path.parent.mkdir(parents=True, exist_ok=True)
    client = QdrantClient(path=str(index_path))
    try:
        if client.collection_exists(COLLECTION):
            client.delete_collection(COLLECTION)
        client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=vectors.shape[1], distance=models.Distance.COSINE),
        )
        client.upsert(COLLECTION, points=points, wait=True)
    finally:
        client.close()
    return len(chunks)


if __name__ == "__main__":
    count = ingest()
    print(f"Indexed {count} chunks in {INDEX_PATH}")
