import streamlit as st
import spacy
from collections import Counter

st.set_page_config(
    page_title="Entity SEO Analyzer",
    page_icon="🌏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS (matching your other pages) ───────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] { background: #0d1017 !important; border-right: 1px solid #1e2430; }
header[data-testid="stHeader"] { background: transparent !important; }

/* Section labels & titles */
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #f5b800;
    margin-bottom: 0.5rem;
}
.sec-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.9rem;
    color: #f0ede6;
    margin: 0 0 0.8rem;
}
.sec-body {
    color: #7a7870;
    font-size: 0.96rem;
    line-height: 1.65;
    max-width: 680px;
}

/* Content blocks */
.content-block {
    background: #0d1017;
    padding: 2rem 1.8rem;
    border-radius: 4px;
    border: 1px solid #1e2430;
    margin-bottom: 1.8rem;
}

/* Entity tags */
.entity-tag {
    display: inline-block;
    background: #1a1f2b;
    color: #e8e6e0;
    padding: 8px 14px;
    margin: 6px 4px;
    border-radius: 4px;
    font-family: 'DM Mono', monospace;
    font-size: 0.9rem;
    border: 1px solid #2a3140;
}
.entity-tag b {
    color: #f5b800;
}

/* Metrics */
.stMetric {
    background: #0d1017;
    padding: 1rem;
    border-radius: 4px;
    border: 1px solid #1e2430;
}
</style>
""", unsafe_allow_html=True)

# ── HERO / INTRODUCTION ─────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Entity SEO Analysis</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Entity SEO Analyzer</div>', unsafe_allow_html=True)

st.markdown("""
<div class="sec-body">
<p>Entity analysis helps identify <strong>important concepts</strong> inside your article.</p>
<p>Modern search engines rely on <strong>entities and their relationships</strong> to understand topical depth and authority.</p>
<p>This tool extracts entities such as:</p>
<ul style="color:#9a9890; line-height:1.7;">
<li>People</li>
<li>Locations</li>
<li>Organizations</li>
<li>Products</li>
<li>Events</li>
<li>Concepts</li>
</ul>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr style="border:1px solid #1a1e28; margin:3rem 0 2.5rem;">', unsafe_allow_html=True)

# ── INPUT SECTION ───────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Analysis</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Paste Your Article</div>', unsafe_allow_html=True)

article_text = st.text_area(
    "",
    placeholder="Paste your article here to extract entities and analyze semantic topical coverage...",
    height=320,
    label_visibility="collapsed"
)

# ── ANALYZE BUTTON ──────────────────────────────────────────────────────────
if st.button("Analyze Entities", type="primary", use_container_width=True):

    if not article_text.strip():
        st.error("Please paste an article first.")
        st.stop()

    with st.spinner("Extracting entities using spaCy..."):
        @st.cache_resource
        def load_model():
            return spacy.load("en_core_web_sm")
        
        nlp = load_model()
        doc = nlp(article_text)

        # Entity Extraction
        entities = [(ent.text.strip(), ent.label_) for ent in doc.ents if len(ent.text.strip()) > 2]

        if not entities:
            st.error("No entities detected. Try using richer content.")
            st.stop()

        entity_counts = Counter(entities)

    st.markdown('<div class="sec-title" style="font-size:1.6rem; margin-top:2rem;">Detected Entities</div>', unsafe_allow_html=True)

    for (entity, label), count in entity_counts.most_common():
        st.markdown(
            f"""
            <span class="entity-tag">
                <b>{entity}</b> <span style="color:#6a6860">({label})</span> — {count}x
            </span>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")

    # Metrics
    total_mentions = sum(entity_counts.values())
    unique_entities = len(entity_counts)
    total_words = len(article_text.split())

    entity_density = total_mentions / total_words if total_words > 0 else 0
    entity_diversity = unique_entities / total_mentions if total_mentions > 0 else 0

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Entity Mentions", total_mentions)
        st.metric("Entity Density", f"{entity_density:.3f}")

    with col2:
        st.metric("Unique Entities", unique_entities)
        st.metric("Entity Diversity", f"{entity_diversity:.3f}")

    st.progress(min(entity_density * 4, 1.0))

    # SEO Interpretation
    st.markdown('<div class="sec-title" style="font-size:1.6rem; margin-top:2.5rem;">SEO Interpretation</div>', unsafe_allow_html=True)

    if entity_density > 0.045:
        st.success("Excellent entity-rich content. Strong semantic authority signals.")
    elif entity_density > 0.025:
        st.warning("Moderate entity coverage. Consider adding more topic-specific entities.")
    else:
        st.error("Low entity coverage. Content may lack contextual depth.")

    if entity_diversity < 0.5:
        st.info("You are repeating few entities too often. Add broader contextual references.")

    # Why Entities Matter
    st.markdown("""
    <div class="content-block">
        <h3 style="color:#f0ede6;">Why Entities Matter in SEO</h3>
        <p>Search engines build <strong>knowledge graphs</strong> using entities.</p>
        <p>Entity-rich content usually results in:</p>
        <ul style="color:#9a9890;">
            <li>stronger topical authority</li>
            <li>deeper semantic understanding</li>
            <li>improved ranking potential</li>
            <li>better AI search visibility</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# Footer to match other pages
st.markdown("""
<div style="margin-top:5rem; padding-top:2rem; border-top:1px solid #1a1e28; text-align:center; color:#3a3e4a; font-family:'DM Mono', monospace; font-size:0.75rem;">
Entity SEO Analyzer • Powered by spaCy • Part of AiGeoPacific
</div>
""", unsafe_allow_html=True)