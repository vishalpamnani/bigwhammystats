import streamlit as st

from services.articles import (
    article_url,
    find_article,
    format_article_date,
    load_articles,
    render_article_body,
    render_cover_image,
)
from utils import add_logo_fixed

st.set_page_config(page_title="Big Whammy Articles", layout="wide")
add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

query_slug = st.query_params.get("slug", "")
if isinstance(query_slug, list):
    query_slug = query_slug[0] if query_slug else ""

if query_slug:
    article = find_article(query_slug)
    if not article:
        st.error("Article not found, or it is still in draft.")
        if st.button("Back to articles"):
            st.query_params.clear()
            st.rerun()
        st.stop()

    if st.button("← All articles"):
        st.query_params.clear()
        st.rerun()

    st.title(article.title)
    st.caption(
        f"{format_article_date(article)} · {article.author} · {article.category}"
    )
    if article.tags:
        st.caption("Tags: " + ", ".join(article.tags))

    render_cover_image(article)
    render_article_body(article)
    st.stop()

st.title("📝 Articles")
st.caption("Big Whammy stories, awards, reviews, and announcements.")

articles = load_articles()

if not articles:
    st.info("No published articles yet.")
    st.stop()

st.subheader("Latest")
for index, article in enumerate(articles):
    with st.container(border=True):
        new_badge = ""
        if index == 0:
            new_badge = (
                ' <span style="display:inline-block; margin-left:0.35rem; '
                'padding:0.14rem 0.45rem; border:1px solid #9bd5ad; '
                'border-radius:999px; background:#eaf7ee; color:#176b3a; '
                'font-size:0.55em; font-weight:700; letter-spacing:0.04em; '
                'vertical-align:middle;">NEW</span>'
            )
        st.markdown(
            f"### [{article.title}]({article_url(article.slug)}){new_badge}",
            unsafe_allow_html=True,
        )
        st.caption(
            f"{format_article_date(article)} · {article.author} · {article.category}"
        )
        if article.summary:
            st.write(article.summary)
        if article.tags:
            st.caption("Tags: " + ", ".join(article.tags))
