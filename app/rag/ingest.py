from dataclasses import dataclass
from pathlib import Path

import chromadb

from app.config import settings
from app.rag.retriever import get_collection

DOCS_DIR = Path(__file__).parent / "docs"


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


def split_markdown(text: str, source: str) -> list[Chunk]:
    """Split one markdown file into one chunk per '## ' section."""
    title = source
    heading = "Overview"
    lines: list[str] = []
    sections: list[tuple[str, str]] = []

    def flush():
        body = "\n".join(lines).strip()
        if body:
            sections.append((heading, body))

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
            lines = []
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            lines.append(line)
    flush()

    chunks = []
    for i, (section, body) in enumerate(sections):
        chunks.append(
            Chunk(
                id=f"{source}::{i}",
                # Prepend title and section so the embedding captures the topic
                text=f"{title} - {section}\n{body}",
                metadata={"source": source, "title": title, "section": section},
            )
        )
    return chunks


def load_chunks(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        chunks.extend(split_markdown(path.read_text(encoding="utf-8"), path.name))
    return chunks


def ingest(docs_dir: Path = DOCS_DIR) -> int:
    """Rebuild the vector collection from scratch. Returns the chunk count."""
    chunks = load_chunks(docs_dir)

    client = chromadb.PersistentClient(path=settings.chroma_path)
    try:
        client.delete_collection(settings.chroma_collection)
    except Exception:
        pass  # collection did not exist yet

    collection = get_collection()
    collection.add(
        ids=[c.id for c in chunks],
        documents=[c.text for c in chunks],
        metadatas=[c.metadata for c in chunks],
    )
    return len(chunks)