"""
Run with:  streamlit run app.py
"""

import streamlit as st

from config import DEFAULT_MAX_PAGES, EMBEDDING_PROVIDER, LLM_PROVIDER, MIN_SIMILARITY_SCORE
from pipeline import FAQBot

st.set_page_config(page_title="SiteScout", layout="wide")

if "bot" not in st.session_state:
    st.session_state.bot = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "indexed_url" not in st.session_state:
    st.session_state.indexed_url = None

with st.sidebar:
    st.title("SiteScout")
    st.caption("Give it a homepage. It reads the homepage *and* its subpages, "
               "then answers questions based on that.")
    st.caption(f"Model: **{LLM_PROVIDER}** · Embeddings: **{EMBEDDING_PROVIDER}** "
               f"(set in `.env`)")

    website_url = st.text_input("Website URL", placeholder="https://example.com")
    max_pages = st.slider("Max subpages to crawl", min_value=5, max_value=150,
                           value=DEFAULT_MAX_PAGES, step=5,
                           help="Higher = more thorough but slower/costlier to index.")

    force_rebuild = st.checkbox("Force re-crawl (ignore cache)", value=False)

    build_clicked = st.button("Build Knowledge Base", type="primary",
                               use_container_width=True)

    if build_clicked:
        if not website_url.strip():
            st.error("Please enter a website URL first.")
        else:
            st.session_state.messages = []
            status_box = st.empty()
            progress_bar = st.progress(0)

            def progress_callback(message: str, done: int, total: int):
                status_box.write(message)
                if total > 0:
                    progress_bar.progress(min(done / total, 1.0))

            try:
                bot = FAQBot(website_url.strip(), max_pages=max_pages)
                with st.spinner("Working..."):
                    bot.build_knowledge_base(
                        progress_callback=progress_callback,
                        force_rebuild=force_rebuild,
                    )
                st.session_state.bot = bot
                st.session_state.indexed_url = website_url.strip()
                st.success(
                    f"Indexed {bot.pages_indexed} pages "
                    f"({bot.chunks_indexed} chunks). Ask away!"
                )
            except Exception as e:
                st.error(f"Something went wrong: {e}")

    if st.session_state.indexed_url:
        st.divider()
        st.caption(f"Currently answering for:\n**{st.session_state.indexed_url}**")

    st.divider()
    st.subheader("Topic guardrail")
    guardrail_threshold = st.slider(
        "Guardrail strictness (minimum similarity)",
        min_value=0.0, max_value=0.6, value=MIN_SIMILARITY_SCORE, step=0.02,
        help="Higher = stricter (more questions get refused as off-topic). "
             "Lower = looser (more questions get through to the AI model). "
             "Tune this per site if it feels too strict or too loose.",
    )

st.header("Ask a question")

if not st.session_state.bot:
    st.info("Enter a website URL in the sidebar and click **Build Knowledge Base** "
            "to get started.")
else:
    def render_answer(result):
        st.markdown(result.answer)
        if result.blocked_by_guardrail:
            st.caption("Blocked by the topic guardrail before reaching the AI model ")
        elif result.sources:
            with st.expander("Sources"):
                for src in result.sources:
                    st.markdown(f"- [{src.title}]({src.url}) (score: {src.score:.2f})")

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                render_answer(msg["result"])
            else:
                st.markdown(msg["content"])

    question = st.chat_input("Ask something about the website...")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = st.session_state.bot.answer(question, min_score=guardrail_threshold)
                render_answer(result)

        st.session_state.messages.append({"role": "assistant", "result": result})
