from __future__ import annotations

import hashlib
import os
import pickle
from dataclasses import dataclass

import faiss
import numpy as np

from config import (
    CACHE_DIR,
    EMBEDDING_PROVIDER,
    GEMINI_API_KEY,
    GEMINI_EMBEDDING_MODEL,
    OPENAI_API_KEY,
    OPENAI_EMBEDDING_MODEL,
)
from chunker import Chunk

_openai_client = None
_gemini_client = None


def _get_openai_client():
    global _openai_client
    if _openai_client is None:
        if not OPENAI_API_KEY:
            raise RuntimeError(
                "OPENAI_API_KEY is not set, but EMBEDDING_PROVIDER=openai - "
                "see .env.example."
            )
        from openai import OpenAI
        _openai_client = OpenAI(api_key=OPENAI_API_KEY)
    return _openai_client


def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set, but EMBEDDING_PROVIDER=gemini "
                "(the default) - get a free key at https://aistudio.google.com/apikey "
                "and add it to your .env file."
            )
        from google import genai
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    return _gemini_client


@dataclass
class SearchResult:
    text: str
    url: str
    title: str
    score: float


def cache_key_for(base_url: str, max_pages: int) -> str:
    """Deterministic short hash so the same site+settings reuse the same cache dir."""
    raw = f"{base_url}|{max_pages}|{EMBEDDING_PROVIDER}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _embed_openai(texts: list[str]) -> np.ndarray:
    client = _get_openai_client()
    all_vectors: list[list[float]] = []
    batch_size = 100 
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(model=OPENAI_EMBEDDING_MODEL, input=batch)
        all_vectors.extend([item.embedding for item in response.data])
    return np.array(all_vectors, dtype="float32")


def _embed_gemini(texts: list[str], task_type: str) -> np.ndarray:
    from google.genai.types import EmbedContentConfig

    client = _get_gemini_client()
    all_vectors: list[list[float]] = []
    batch_size = 20 
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.models.embed_content(
            model=GEMINI_EMBEDDING_MODEL,
            contents=batch,
            config=EmbedContentConfig(task_type=task_type),
        )
        all_vectors.extend([e.values for e in response.embeddings])
    return np.array(all_vectors, dtype="float32")


def _embed_batch(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> np.ndarray:
    if EMBEDDING_PROVIDER == "openai":
        return _embed_openai(texts)
    return _embed_gemini(texts, task_type=task_type)


def _normalize(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize so inner product == cosine similarity."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1e-10
    return vectors / norms


class VectorStore:
    def __init__(self, index_dir: str):
        self.index_dir = index_dir
        self.index: faiss.Index | None = None
        self.chunks: list[Chunk] = []

    # -- building -------------------------------------------------------------
    def build(self, chunks: list[Chunk], progress_callback=None) -> None:
        if not chunks:
            raise ValueError("No chunks to index - crawl returned no usable text.")

        self.chunks = chunks
        texts = [c.text for c in chunks]

        vectors = _embed_batch(texts, task_type="RETRIEVAL_DOCUMENT")
        vectors = _normalize(vectors)

        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

        if progress_callback:
            progress_callback(len(chunks), len(chunks))

    # -- searching --------------------------------------------------------------
    def similarity_search(self, query: str, k: int = 5) -> list[SearchResult]:
        if self.index is None:
            raise RuntimeError("Vector store is empty - call build() or load() first.")

        query_vector = _embed_batch([query], task_type="RETRIEVAL_QUERY")
        query_vector = _normalize(query_vector)

        scores, indices = self.index.search(query_vector, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            chunk = self.chunks[idx]
            results.append(
                SearchResult(text=chunk.text, url=chunk.url, title=chunk.title, score=float(score))
            )
        return results

    # -- persistence --------------------------------------------------------------
    def save(self) -> None:
        os.makedirs(self.index_dir, exist_ok=True)
        faiss.write_index(self.index, os.path.join(self.index_dir, "index.faiss"))
        with open(os.path.join(self.index_dir, "chunks.pkl"), "wb") as f:
            pickle.dump(self.chunks, f)

    def load(self) -> bool:
        """Returns True if a cached index was found and loaded, else False."""
        index_path = os.path.join(self.index_dir, "index.faiss")
        chunks_path = os.path.join(self.index_dir, "chunks.pkl")
        if not (os.path.exists(index_path) and os.path.exists(chunks_path)):
            return False

        self.index = faiss.read_index(index_path)
        with open(chunks_path, "rb") as f:
            self.chunks = pickle.load(f)
        return True

    @staticmethod
    def cache_dir_for(base_url: str, max_pages: int) -> str:
        return os.path.join(CACHE_DIR, cache_key_for(base_url, max_pages))
