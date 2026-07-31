from getpass import getpass
import os
from dotenv import load_dotenv

# Load variables from a local .env file if present (never commit this file!)
load_dotenv()
# Default chat (gemini-2.5-flash) and embeddings (gemini-embedding-001)
# Swap either independently if you prefer OpenAI/Anthropic.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "gemini").lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Models
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
ANTHROPIC_CHAT_MODEL = os.getenv("ANTHROPIC_CHAT_MODEL", "claude-sonnet-4-6")

DEFAULT_MAX_PAGES = int(os.getenv("MAX_PAGES", 40))
CRAWL_DELAY_SECONDS = float(os.getenv("CRAWL_DELAY_SECONDS", 0.2))
REQUEST_TIMEOUT_SECONDS = int(os.getenv("REQUEST_TIMEOUT_SECONDS", 10))
REPO_URL = os.getenv("REPO_URL", "https://github.com/")

SYSTEM_USER = getpass.getuser() or 'anonymous'
USER_AGENT = "SiteScout/1.0 (User:${SYSTEM_USER}; SOURCE:${REPO_URL})"

SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".zip", ".mp4", ".mp3",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".css", ".js", ".ico",
    ".webp", ".woff", ".woff2", ".ttf",
)

CHUNK_SIZE_WORDS = int(os.getenv("CHUNK_SIZE_WORDS", 220))
CHUNK_OVERLAP_WORDS = int(os.getenv("CHUNK_OVERLAP_WORDS", 40))

TOP_K_CHUNKS = int(os.getenv("TOP_K_CHUNKS", 5))

MIN_SIMILARITY_SCORE = float(os.getenv("MIN_SIMILARITY_SCORE", 0.30))

MAX_QUESTION_LENGTH_CHARS = int(os.getenv("MAX_QUESTION_LENGTH_CHARS", 1000))

CACHE_DIR = os.getenv("CACHE_DIR", ".cache")
