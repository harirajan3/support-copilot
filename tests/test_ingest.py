from app.rag.ingest import load_chunks, split_markdown

SAMPLE = """# Sample Policy

## First rule
Do this.

## Second rule
Do that.
"""


def test_split_markdown_one_chunk_per_section():
    chunks = split_markdown(SAMPLE, "sample.md")
    assert len(chunks) == 2
    assert chunks[0].metadata["section"] == "First rule"
    assert chunks[0].text.startswith("Sample Policy - First rule")


def test_real_docs_load_with_metadata():
    chunks = load_chunks()
    assert len(chunks) > 30
    assert all(c.metadata["source"].endswith(".md") for c in chunks)