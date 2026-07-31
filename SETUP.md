# Setup Guide — Website FAQ Bot

This guide gets you from a zip file to a running chatbot in about 5 minutes.
By default this runs entirely on **Gemini's free tier** — no OpenAI billing
required.

## 1. What you need first

- Python 3.10 or newer (`python3 --version` to check)
- A free Gemini API key — get one at https://aistudio.google.com/apikey. This one key covers both answer generation and embeddings by default.

That's it for the default setup. (Optional: OpenAI or Anthropic keys if you want to swap providers — see step 5.)

## 2. Unzip and enter the project

```bash
unzip website_chat_bot.zip
cd website_chat_bot
```

## 3. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate.bat
```

## 4. Install dependencies

```bash
pip install -r requirements.txt
```

## 5. Add your API key

```bash
cp .env.example .env
```

Open `.env` and paste in your key:

```
LLM_PROVIDER=gemini
EMBEDDING_PROVIDER=gemini
GEMINI_API_KEY=...your API key...
```

**Want to use OpenAI or Claude instead?** Just change the provider line(s)
and add the matching key — everything else in the code stays the same:

```
LLM_PROVIDER=openai            # or "anthropic"
EMBEDDING_PROVIDER=openai      # anthropic has no embeddings API, so if
                               # LLM_PROVIDER=anthropic you still need
                               # EMBEDDING_PROVIDER set to gemini or openai
OPENAI_API_KEY=sk-...
```

## 6. Run it

```bash
streamlit run app.py
```

Your browser should open automatically to `http://localhost:8501`.

## 7. Use it

1. Paste a website's homepage URL in the sidebar, e.g. `https://docs.streamlit.io`
2. (Optional) Adjust "Max subpages to crawl" — start small (10-20) the first time.
3. Click **Build Knowledge Base** and watch the progress.
4. Ask a question in the chat box. Each answer shows its **Sources**.

**Tuning:** if you find legitimate questions getting rejected, lower
`MIN_SIMILARITY_SCORE` in `.env` (try 0.20). If off-topic questions are
slipping through, raise it (try 0.40). The right value depends a bit on how
narrow/broad the indexed site's content is.

## Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| `GEMINI_API_KEY is not set` | You forgot to fill in `.env`, or didn't save it in the project root |
| Crawl finds 0 or very few pages | The site may block bots, require JavaScript to render content, or subpages live on a different subdomain than the URL you gave (the crawler only follows links on the exact same domain) |
| Legitimate answers say "doesn't look like something covered" | Lower `MIN_SIMILARITY_SCORE` in `.env` (see above), or increase "Max subpages to crawl" so more content gets indexed |
| Off-topic questions still get answered | Raise `MIN_SIMILARITY_SCORE` in `.env` |
| `faiss` fails to install on Apple Silicon / Windows | Make sure you're using `faiss-cpu` (already in requirements.txt) and a recent pip: `pip install --upgrade pip` then retry |
| Hitting Gemini free-tier rate limits | The free tier has requests-per-minute and requests-per-day caps that vary by model — check https://aistudio.google.com for your current limits, or switch to a different Gemini model / provider in `.env` |

## Deploying so others can use it (optional)

**Streamlit Community Cloud** (free):

1. Push this project to a GitHub repo (`.gitignore` already excludes `.env`
   and cache — never commit real API keys)
2. Go to https://share.streamlit.io, connect your repo, set `app.py` as entrypoint
3. In the app's "Secrets" settings, paste the same contents as your `.env` file
4. Deploy — you'll get a shareable URL