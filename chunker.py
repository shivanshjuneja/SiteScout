from __future__ import annotations

from dataclasses import dataclass

from config import CHUNK_OVERLAP_WORDS, CHUNK_SIZE_WORDS
from crawler import CrawledPage


@dataclass
class Chunk:
    text: str
    url: str
    title: str
    chunk_index: int


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE_WORDS,
               overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    words = text.split()
    if not words:
        return []

    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(words), step):
        window = words[start : start + chunk_size]
        if not window:
            break
        chunks.append(" ".join(window))
        if start + chunk_size >= len(words):
            break
    return chunks


def chunk_pages(pages: list[CrawledPage]) -> list[Chunk]:
    all_chunks: list[Chunk] = []
    for page in pages:
        text_chunks = chunk_text(page.text)
        for i, text in enumerate(text_chunks):
            all_chunks.append(
                Chunk(text=text, url=page.url, title=page.title, chunk_index=i)
            )
    return all_chunks
