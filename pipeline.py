from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from chunker import chunk_pages
from config import MAX_QUESTION_LENGTH_CHARS, MIN_SIMILARITY_SCORE, TOP_K_CHUNKS
from crawler import WebsiteCrawler
from llm import generate_answer
from vectorstore import SearchResult, VectorStore

NOT_RELEVANT_MESSAGE = (
    "That doesn't look like something covered on this website, so I don't "
    "have a answer for it. Please, try asking about topics the site "
    "actually covers, or rephrase your question."
)

QUESTION_TOO_LONG_MESSAGE = (
    "That question is too long for me to process as a single FAQ query "
    f"(max {MAX_QUESTION_LENGTH_CHARS} characters). Try breaking it into "
    "smaller, more specific questions."
)

EMPTY_QUESTION_MESSAGE = "Please type a question to get started."


@dataclass
class AnswerResult:
    answer: str
    sources: list[SearchResult]
    blocked_by_guardrail: bool = False


class FAQBot:
    def __init__(self, base_url: str, max_pages: int = 40):
        self.base_url = base_url
        self.max_pages = max_pages
        self.vector_store = VectorStore(VectorStore.cache_dir_for(base_url, max_pages))
        self.pages_indexed = 0
        self.chunks_indexed = 0

    def is_cached(self) -> bool:
        """Check (without loading) whether this site+settings were indexed before."""
        return self.vector_store.load()

    def build_knowledge_base(
        self,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        force_rebuild: bool = False,
    ) -> None:
        if not force_rebuild and self.vector_store.load():
            self.chunks_indexed = len(self.vector_store.chunks)
            self.pages_indexed = len({c.url for c in self.vector_store.chunks})
            if progress_callback:
                progress_callback("Loaded cached knowledge base.", 1, 1)
            return

        if progress_callback:
            progress_callback(f"Crawling {self.base_url} ...", 0, self.max_pages)

        crawler = WebsiteCrawler(self.base_url, max_pages=self.max_pages)

        def _crawl_progress(done, total, url):
            if progress_callback:
                progress_callback(f"Crawled: {url}", done, total)

        pages = crawler.crawl(progress_callback=_crawl_progress)
        self.pages_indexed = len(pages)

        if progress_callback:
            progress_callback("Splitting pages into chunks ...", 0, 1)
        chunks = chunk_pages(pages)
        self.chunks_indexed = len(chunks)

        if progress_callback:
            progress_callback(f"Embedding {len(chunks)} chunks ...", 0, len(chunks))
        self.vector_store.build(chunks)
        self.vector_store.save()

        if progress_callback:
            progress_callback("Knowledge base ready.", 1, 1)

    def answer(
        self,
        question: str,
        top_k: int = TOP_K_CHUNKS,
        min_score: float = MIN_SIMILARITY_SCORE,
    ) -> AnswerResult:
        # --- Guardrail 1: reject empty / absurdly long "questions" up front --
        # No embedding call, no LLM call - just string checks.
        question = question.strip()
        if not question:
            return AnswerResult(answer=EMPTY_QUESTION_MESSAGE, sources=[], blocked_by_guardrail=True)
        if len(question) > MAX_QUESTION_LENGTH_CHARS:
            return AnswerResult(answer=QUESTION_TOO_LONG_MESSAGE, sources=[], blocked_by_guardrail=True)

        # --- Retrieval: find the most relevant chunks for this question ------
        top_chunks = self.vector_store.similarity_search(question, k=top_k)

        # --- Guardrail 2: relevance gate - THE key guardrail ------------------
        # If nothing retrieved is actually close to the question, the topic
        # isn't covered by this website.
        if not top_chunks or top_chunks[0].score < min_score:
            return AnswerResult(answer=NOT_RELEVANT_MESSAGE, sources=[], blocked_by_guardrail=True)

        # --- Only now does a question reach the AI model ----------------------
        answer_text = generate_answer(question, top_chunks)
        return AnswerResult(answer=answer_text, sources=top_chunks, blocked_by_guardrail=False)
