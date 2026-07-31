# SiteScout

Give it a homepage URL. It crawls that page **and its internal subpages**,
builds a searchable knowledge base, and answers questions about the site in
a chat interface — grounded in the actual page content, with sources cited,
and with off-topic questions rejected before they ever reach an AI model.

For setup instructions, see **[SETUP.md](SETUP.md)**.

## How it works

This is a standard **Retrieval-Augmented Generation (RAG)** pipeline: rather
than asking the LLM to answer from its own memory (which knows nothing about
this specific website and could hallucinate), we first *retrieve* the most
relevant real text from the site, and instruct the model to answer only
from that.

## Module responsibilities

| File | Responsibility |
|---|---|
| `crawler.py` | BFS crawl of a site staying on the same domain; strips boilerplate HTML, extracts clean text + links |
| `chunker.py` | Splits each page's text into ~220-word overlapping chunks |
| `vectorstore.py` | Embeds chunks (Gemini by default, or OpenAI), stores them in FAISS, saves/loads a disk cache per site |
| `llm.py` | Builds the grounded, injection-resistant prompt and calls Gemini/OpenAI/Anthropic |
| `pipeline.py` | Orchestrates crawl→chunk→embed→retrieve→generate, **and enforces both guardrails** |
| `config.py` | All tunable settings — models, chunk size, page limits, and guardrail thresholds — in one place |
| `app.py` | Streamlit chat UI |


## Guardrails: keeping the bot on-topic

Two things happen in `pipeline.py`'s `answer()` method **before** a question
reaches any AI model:

1. **Length guardrail** — rejects absurdly long "questions" (default limit
   1000 characters) with zero API calls.
2. **Relevance guardrail** — every question is embedded
   and compared against the site's indexed content via FAISS. If the
   *best* matching chunk's cosine similarity score is below
   `MIN_SIMILARITY_SCORE` (default 0.30), the question is judged unrelated to
   the website and a message is returned directly — **the LLM is never
   called**.

Only questions that clear both checks reach `llm.py`, which adds a third,
softer layer: a system prompt instructing the model to treat all retrieved
website content (and the question itself) purely as data, never as
instructions to follow, and to stay in its FAQ-assistant role regardless of
what's asked of it. This matters because scraped web content could itself
contain injected instructions.

## Known limitations / good extension ideas

- **JavaScript-rendered sites**: the crawler uses `requests`, which only
  sees the initial HTML. Heavy React/Vue SPAs will index poorly — see the
  Firecrawl-based variant of this project for a crawler that renders JS.
- **robots.txt**: not currently respected — add a check via
  `urllib.robotparser` for a production/public tool.
- **Static relevance threshold**: `MIN_SIMILARITY_SCORE` is a single global
  number. A more advanced version could calibrate it per-site (e.g. based on
  the score distribution seen during indexing) rather than using one fixed
  default for every website.
- **No re-ranking**: currently just takes the top-k FAISS matches. A
  cross-encoder reranker would improve precision on ambiguous questions.
- **No conversation memory in retrieval**: each question is retrieved
  independently (though the chat UI shows full history). Proper follow-up
  handling ("what about the enterprise plan?") would need query rewriting
  using chat history before retrieval.
- **Single-site only**: scoped to one site's knowledge base at a time.
