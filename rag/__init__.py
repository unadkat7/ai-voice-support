"""Local knowledge-base ingestion and retrieval, independent of the voice agent."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge_base"
INDEX_PATH = PROJECT_ROOT / "data" / "qdrant"
COLLECTION = "novatech_knowledge"
