import logging

from app.llm.client import chat

logging.basicConfig(level=logging.INFO)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("google_genai").setLevel(logging.WARNING)

result = chat("Explain what a vector database is in one sentence.")
print(result.text)
print(result)