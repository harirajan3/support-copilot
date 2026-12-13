import sys

from app.rag.retriever import search

DEFAULT_QUERIES = [
    "How many days do I have to return an item?",
    "Is shipping free?",
    "I forgot my password",
]

if __name__ == "__main__":
    queries = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else DEFAULT_QUERIES
    for q in queries:
        print(f"\nQ: {q}")
        for hit in search(q, k=3):
            print(f"  {hit['distance']:.3f}  {hit['source']} > {hit['section']}")