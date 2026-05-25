import streamlit as st

st.set_page_config(
    page_title="About AI Citation Analyzer",
    page_icon="🌏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS (Same as your main landing page) ─────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

/* Base dark theme */
html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] { background: #0d1017 !important; border-right: 1px solid #1e2430; }
[data-testid="stSidebar"] * { color: #c8c6c0 !important; }
header[data-testid="stHeader"] { background: transparent !important; }

/* Section labels & titles */
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 1rem;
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
    margin: 0 0 0.4rem;
}
.sec-body {
    color: #7a7870;
    font-size: 0.96rem;
    line-height: 1.65;
    max-width: 520px;
}

/* Tool cards grid */
.tools-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 2fr));
    gap: 1px;
    background: #1e2430;
    border: 1px solid #1e2430;
    border-radius: 4px;
    overflow: hidden;
    margin: 2rem 0 3rem;
}
.tool-card {
    background: #0d1017;
    padding: 2rem 1.8rem;
    transition: background 0.2s;
}
.tool-card:hover { background: #101420; }
.tool-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.1rem;
    color: #f0ede6;
    margin-bottom: 0.6rem;
}
.tool-purpose {
    font-size: 0.9rem;
    color: #9a9890;
    margin-bottom: 0.8rem;
}
.tool-feature {
    font-size: 0.87rem;
    color: #6a6860;
    line-height: 1.6;
}
.tool-link {
    display: inline-block;
    margin-top: 1.2rem;
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    color: #f5b800;
    border: 1px solid #f5b800;
    padding: 0.5rem 1.2rem;
    border-radius: 2px;
    text-decoration: none;
    transition: all 0.2s;
}
.tool-link:hover {
    background: #f5b800;
    color: #0a0c10;
}

/* Content blocks */
.content-block {
    background: #0d1017;
    padding: 2rem 1.8rem;
    border-radius: 4px;
    border: 1px solid #1e2430;
    margin-bottom: 1.5rem;
}
.content-block h3 {
    font-family: 'Syne', sans-serif;
    color: #f0ede6;
    margin-bottom: 1rem;
}

/* FAQ */
.faq-item {
    background: #0d1017;
    border: 1px solid #1e2430;
    border-radius: 4px;
    margin-bottom: 0.8rem;
    overflow: hidden;
}
</style>
""", unsafe_allow_html=True)

# ── HERO ────────────────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">ABOUT</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">AI Citation Readiness Analyzer</div>', unsafe_allow_html=True)

st.markdown("""
<div class="sec-body" style="max-width:680px; margin-bottom:2.5rem;">
<p>Understand how ready your content is for <strong>AI Search and Generative Engines</strong></p>

<p>Modern search engines and AI assistants evaluate content using <strong>semantic signals</strong>, not just keywords.</p>

<p>This platform analyzes your content using <strong>multiple AI-driven SEO signals</strong> to help you improve:</p>

<ul style="color:#9a9890; line-height:1.7;">
<li>semantic depth</li>
<li>topical relevance</li>
<li>SERP alignment</li>
<li>entity coverage</li>
<li>sentence strength</li>
</ul>

<p><strong>The goal is simple: Help your content become citation-ready for AI search systems.</strong></p>
</div>
""", unsafe_allow_html=True)

# ── TOOLS SECTION ───────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Platform Tools</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Tools Included in This Platform</div>', unsafe_allow_html=True)
st.markdown('<p class="sec-body">Each tool analyzes a different semantic signal used by modern search engines and AI systems.</p>', unsafe_allow_html=True)

st.markdown('<div class="tools-grid">', unsafe_allow_html=True)

tools = [
    {"Tool": "AI Citation Readiness Analyzer", "Purpose": "Overall GEO readiness score", "Feature": "Combines all signals into one score", "Link": "ai_citation_analyzer"},
    {"Tool": "Semantic Density Analyzer", "Purpose": "Measures topical cohesion", "Feature": "Evaluates how tightly concepts relate", "Link": "Semantic_Density"},
    {"Tool": "Cosine Similarity Analyzer", "Purpose": "Measures topic alignment", "Feature": "Compares article meaning with keyword", "Link": "Cosine_Similarity"},
    {"Tool": "SERP Semantic Analyzer", "Purpose": "Compare with ranking pages", "Feature": "Checks alignment with top results", "Link": "SERP_Analyzer"},
    {"Tool": "Entity SEO Analyzer", "Purpose": "Identify important entities", "Feature": "Extracts people, places, concepts", "Link": "Entity_SEO_Analyzer"}
]

for tool in tools:
    st.markdown(f"""
    <div class="tool-card">
        <div class="tool-title">{tool['Tool']}</div>
        <div class="tool-purpose">{tool['Purpose']}</div>
        <div class="tool-feature">{tool['Feature']}</div>
        <a href="/{tool['Link']}" target="_self" class="tool-link">→ Open Tool</a>
    </div>
    """, unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# ── WHY THIS TOOL EXISTS ────────────────────────────────────────────────────
st.markdown('<hr style="border:1px solid #1a1e28; margin:3rem 0 2rem;">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">The Problem</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Why This Tool Exists</div>', unsafe_allow_html=True)

st.markdown("""
<div class="content-block">
<p>Search engines are evolving beyond traditional keyword matching.</p>
<p>Modern systems — including AI assistants and generative engines — evaluate content based on <strong>semantic understanding</strong>.</p>
<p>However, most SEO tools still focus on:</p>
<ul style="color:#9a9890;">
<li>keyword density</li>
<li>backlinks</li>
<li>simple keyword placement</li>
</ul>
<p>These metrics often fail to measure <strong>how well content communicates meaning</strong>.</p>
<p>This platform was created to help writers and SEO professionals analyze deeper signals such as:</p>
<ul style="color:#9a9890;">
<li>semantic similarity</li>
<li>topical cohesion</li>
<li>entity coverage</li>
<li>SERP semantic alignment</li>
</ul>
</div>
""", unsafe_allow_html=True)

# ── HOW THE TOOLS WORK TOGETHER ─────────────────────────────────────────────
st.markdown('<div class="sec-label">Workflow</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">How These Tools Work Together</div>', unsafe_allow_html=True)
st.markdown('<p class="sec-body">Each analyzer focuses on a different layer of semantic evaluation. When combined, they provide a more complete picture of how search engines and AI systems interpret your content.</p>', unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    st.markdown("""
    <div class="content-block">
    <h3>Content Structure</h3>
    <p>Semantic Density evaluates how closely ideas connect inside your article.<br><br>
    Strong semantic density indicates coherent topical coverage.</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="content-block">
    <h3>Topic Alignment</h3>
    <p>Cosine similarity measures how closely your content matches a specific topic or keyword.</p>
    </div>
    """, unsafe_allow_html=True)

col3, col4 = st.columns(2)
with col3:
    st.markdown("""
    <div class="content-block">
    <h3>SERP Alignment</h3>
    <p>SERP analysis compares your article with ranking pages to identify how similar your content is to successful results.</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="content-block">
    <h3>Entity Coverage</h3>
    <p>Entity analysis identifies key concepts such as people, organizations, locations, and technologies mentioned in your article.</p>
    </div>
    """, unsafe_allow_html=True)

# ── FAQ SECTION ─────────────────────────────────────────────────────────────
st.markdown('<hr style="border:1px solid #1a1e28; margin:3rem 0 2rem;">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">FAQ</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Frequently Asked Questions</div>', unsafe_allow_html=True)

faqs = [
    ("What is semantic density?", "Semantic density measures how strongly ideas within an article connect with each other. Higher density often indicates deeper topical coverage and stronger contextual relationships."),
    ("What does cosine similarity measure?", "Cosine similarity measures how closely two texts align in meaning. It is commonly used to evaluate how well an article matches a target topic or keyword."),
    ("Why compare with SERP results?", "Ranking pages often represent strong topical coverage. Comparing your article with them helps identify whether your content aligns with search intent."),
    ("Why do entities matter for SEO?", "Search engines build knowledge graphs using entities. Entity-rich content helps search engines understand context and relationships between concepts."),
    ("What is AI citation readiness?", "AI citation readiness measures how well content aligns with signals that generative search systems use to reference and summarize information.")
]

for q, a in faqs:
    st.markdown(f"""
    <details class="faq-item" style="padding:1.2rem;">
        <summary style="font-family:'Syne',sans-serif; font-weight:600; cursor:pointer; color:#f0ede6;">{q}</summary>
        <p style="margin-top:1rem; color:#7a7870; line-height:1.65;">{a}</p>
    </details>
    """, unsafe_allow_html=True)

# Optional footer to match the main page style
st.markdown("""
<div style="margin-top:4rem; padding-top:2rem; border-top:1px solid #1a1e28; text-align:center; color:#3a3e4a; font-family:'DM Mono', monospace; font-size:0.75rem;">
AI Citation Readiness Analyzer • Part of AiGeoPacific
</div>
""", unsafe_allow_html=True)