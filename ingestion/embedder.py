"""Batch embeddings via OpenAI text-embedding-3-large at 1536 dimensions."""
import os
from openai import OpenAI

_BATCH_SIZE = 100
_MODEL = "text-embedding-3-large"
_DIMS = 1536


def embed_texts(texts: list[str]) -> list[list[float]]:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    results: list[list[float]] = []
    for i in range(0, len(texts), _BATCH_SIZE):
        batch = texts[i : i + _BATCH_SIZE]
        response = client.embeddings.create(model=_MODEL, input=batch, dimensions=_DIMS)
        results.extend(item.embedding for item in response.data)
    return results
