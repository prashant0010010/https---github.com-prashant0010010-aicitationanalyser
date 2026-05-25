import streamlit as st

st.set_page_config(
    page_title="AiGeoPacific — AI SEO Intelligence",
    page_icon="🌏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

/* ── reset & base ── */
html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] { background: #0d1017 !important; border-right: 1px solid #1e2430; }
[data-testid="stSidebar"] * { color: #c8c6c0 !important; }
[data-testid="stSidebarNav"] a { font-family: 'DM Mono', monospace !important; font-size: 0.82rem !important; }
header[data-testid="stHeader"] { background: transparent !important; }

/* ── hero section ── */
.hero-wrap {
    position: relative;
    padding: 5rem 0 3.5rem;
    overflow: hidden;
}
.hero-grid-bg {
    position: absolute; inset: 0;
    background-image:
        linear-gradient(rgba(255,200,50,0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,200,50,0.04) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
}
.hero-glow {
    position: absolute;
    width: 600px; height: 600px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(255,185,0,0.12) 0%, transparent 70%);
    top: -100px; left: 50%; transform: translateX(-50%);
    pointer-events: none;
}
.badge {
    display: inline-block;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: #f5b800;
    background: rgba(245,184,0,0.1);
    border: 1px solid rgba(245,184,0,0.3);
    padding: 4px 14px;
    border-radius: 2px;
    margin-bottom: 1.4rem;
}
.hero-headline {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: clamp(2.8rem, 6vw, 5rem);
    line-height: 1.02;
    color: #f0ede6;
    letter-spacing: -0.02em;
    margin: 0 0 0.3rem;
}
.hero-headline span {
    color: #f5b800;
    position: relative;
}
.hero-sub {
    font-size: 1.15rem;
    color: #9a9890;
    font-weight: 300;
    line-height: 1.7;
    max-width: 580px;
    margin: 1rem 0 2.4rem;
}
.cta-row { display: flex; gap: 1rem; flex-wrap: wrap; align-items: center; }
.cta-primary {
    display: inline-block;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 0.9rem;
    letter-spacing: 0.04em;
    background: #f5b800;
    color: #0a0c10;
    padding: 0.75rem 2rem;
    border-radius: 2px;
    text-decoration: none;
    transition: background 0.2s;
}
.cta-primary:hover { background: #ffd040; }
.cta-secondary {
    display: inline-block;
    font-family: 'DM Mono', monospace;
    font-size: 0.8rem;
    color: #9a9890;
    border: 1px solid #2a2e3a;
    padding: 0.75rem 1.8rem;
    border-radius: 2px;
    text-decoration: none;
    letter-spacing: 0.04em;
}

/* ── stat strip ── */
.stats-strip {
    display: flex;
    gap: 0;
    border: 1px solid #1e2430;
    border-radius: 4px;
    margin: 3.5rem 0;
    overflow: hidden;
}
.stat-block {
    flex: 1;
    padding: 1.4rem 1.6rem;
    border-right: 1px solid #1e2430;
    background: #0d1017;
}
.stat-block:last-child { border-right: none; }
.stat-num {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 2rem;
    color: #f5b800;
    line-height: 1;
}
.stat-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #555c6e;
    margin-top: 0.4rem;
}

/* ── section label ── */
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.9rem;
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

/* ── feature cards ── */
.cards-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 1px;
    background: #1e2430;
    border: 1px solid #1e2430;
    border-radius: 4px;
    overflow: hidden;
    margin: 2rem 0 3rem;
}
.card {
    background: #0d1017;
    padding: 2rem 1.8rem;
    position: relative;
    transition: background 0.2s;
}
.card:hover { background: #101420; }
.card-icon {
    font-size: 1.8rem;
    margin-bottom: 1.1rem;
    display: block;
}
.card-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1rem;
    color: #e8e6e0;
    margin-bottom: 0.5rem;
}
.card-desc {
    font-size: 0.87rem;
    color: #6a6860;
    line-height: 1.6;
}
.card-tag {
    display: inline-block;
    margin-top: 1.2rem;
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #f5b800;
    background: rgba(245,184,0,0.08);
    padding: 3px 10px;
    border-radius: 2px;
}

/* ── spotlight (citation tool) ── */
.spotlight {
    border: 1px solid rgba(245,184,0,0.25);
    border-radius: 4px;
    background: linear-gradient(135deg, #0d1017 60%, rgba(245,184,0,0.04) 100%);
    padding: 2.8rem 2.4rem;
    position: relative;
    overflow: hidden;
    margin: 1rem 0 3rem;
}
.spotlight-corner {
    position: absolute;
    top: 0; right: 0;
    width: 120px; height: 120px;
    background: radial-gradient(circle at top right, rgba(245,184,0,0.15) 0%, transparent 70%);
}
.spotlight-eyebrow {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #f5b800;
    margin-bottom: 0.6rem;
}
.spotlight-heading {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.6rem;
    color: #f0ede6;
    margin-bottom: 0.9rem;
    line-height: 1.2;
}
.spotlight-desc {
    font-size: 0.92rem;
    color: #7a7870;
    line-height: 1.7;
    max-width: 560px;
    margin-bottom: 1.8rem;
}
.feature-checklist { list-style: none; padding: 0; margin: 0 0 1.8rem; }
.feature-checklist li {
    font-size: 0.88rem;
    color: #c0bdb5;
    padding: 0.3rem 0;
    padding-left: 1.4rem;
    position: relative;
}
.feature-checklist li::before {
    content: "→";
    position: absolute; left: 0;
    color: #f5b800;
    font-family: 'DM Mono', monospace;
}

/* ── workflow steps ── */
.steps { display: flex; gap: 0; margin: 1.5rem 0 3rem; flex-wrap: wrap; }
.step {
    flex: 1; min-width: 160px;
    padding: 1.5rem 1.4rem;
    border-right: 1px solid #1e2430;
    position: relative;
}
.step:last-child { border-right: none; }
.step-num {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.12em;
    color: #f5b800;
    margin-bottom: 0.5rem;
}
.step-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 0.88rem;
    color: #e8e6e0;
    margin-bottom: 0.3rem;
}
.step-desc { font-size: 0.8rem; color: #555c6e; line-height: 1.5; }

/* ── pricing ── */
.price-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 1px;
    background: #1e2430;
    border: 1px solid #1e2430;
    border-radius: 4px;
    overflow: hidden;
    margin: 1.5rem 0 3rem;
}
.price-card {
    background: #0d1017;
    padding: 2rem 1.8rem;
}
.price-card.featured { background: #111620; }
.price-tier {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #555c6e;
    margin-bottom: 0.8rem;
}
.price-card.featured .price-tier { color: #f5b800; }
.price-amount {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 2.2rem;
    color: #f0ede6;
    line-height: 1;
}
.price-amount span { font-size: 1rem; font-weight: 400; color: #555c6e; }
.price-desc { font-size: 0.82rem; color: #555c6e; margin: 0.5rem 0 1.2rem; }
.price-features { list-style: none; padding: 0; margin: 0; }
.price-features li {
    font-size: 0.82rem;
    color: #7a7870;
    padding: 0.28rem 0;
    border-bottom: 1px solid #161b24;
    padding-left: 1.2rem;
    position: relative;
}
.price-features li:last-child { border-bottom: none; }
.price-features li::before { content: "·"; position: absolute; left: 0; color: #f5b800; }

/* ── divider ── */
.sec-divider {
    border: none;
    border-top: 1px solid #1a1e28;
    margin: 3rem 0 2rem;
}

/* ── footer ── */
.footer {
    padding: 2.5rem 0 1.5rem;
    border-top: 1px solid #1a1e28;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
}
.footer-brand {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1rem;
    color: #f5b800;
}
.footer-copy {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    color: #3a3e4a;
    letter-spacing: 0.06em;
}
</style>
""", unsafe_allow_html=True)

# ── HERO ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-wrap">
  <div class="hero-grid-bg"></div>
  <div class="hero-glow"></div>

  <div class="badge">🌏 AI SEO Intelligence · Pacific Region Focus</div>

  <div class="hero-headline">
    Make your content<br>
    <span>impossible to ignore</span><br>
    by AI &amp; search engines.
  </div>

  <p class="hero-sub">
    AiGeoPacific analyzes the semantic density, citation relevance, and topical
    authority of your content — then delivers client-grade PDF reports that show
    exactly what to fix.
  </p>

  <div class="cta-row">
    <a class="cta-primary" href="/ai_citation_analyzer" target="_self">→ Run Citation Audit</a>
    <a class="cta-secondary" href="/Semantic_Density" target="_self">Semantic Analyzer</a>
  </div>
</div>
""", unsafe_allow_html=True)

# ── STATS ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="stats-strip">
  <div class="stat-block">
    <div class="stat-num">5–10</div>
    <div class="stat-label">URLs per audit batch</div>
  </div>
  <div class="stat-block">
    <div class="stat-num">BERT</div>
    <div class="stat-label">Semantic embeddings</div>
  </div>
  <div class="stat-block">
    <div class="stat-num">PDF</div>
    <div class="stat-label">Client-ready reports</div>
  </div>
  <div class="stat-block">
    <div class="stat-num">GEO</div>
    <div class="stat-label">AI citation scoring</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── TOOLS OVERVIEW ──────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Whats inside</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Every tool your content needs</div>', unsafe_allow_html=True)
st.markdown('<p class="sec-body">A full suite of AI-powered analysis tools — from raw semantic scoring to client-deliverable audit reports.</p>', unsafe_allow_html=True)

st.markdown("""
<div class="cards-grid">
  <div class="card">
    <span class="card-icon">🔗</span>
    <div class="card-title">AI Citation Analyzer</div>
    <div class="card-desc">Audit up to 10 URLs at once for AI-citation potential. Scores each page across authority, structure, freshness, and semantic clarity.</div>
    <span class="card-tag">⭐ Primary Selling Tool</span>
  </div>
  <div class="card">
    <span class="card-icon">🧬</span>
    <div class="card-title">Semantic Density Scorer</div>
    <div class="card-desc">Measures how tightly your article's meaning aligns with the target keyword using BERT cosine similarity at sentence level.</div>
    <span class="card-tag">Core Engine</span>
  </div>
  <div class="card">
    <span class="card-icon">✨</span>
    <div class="card-title">Gemini AI Rewriter</div>
    <div class="card-desc">Takes your weak sentences and rewrites them with stronger LSI keyword integration and higher topical relevance.</div>
    <span class="card-tag">Gemini Pro</span>
  </div>
  <div class="card">
    <span class="card-icon">📊</span>
    <div class="card-title">Readability Analyzer</div>
    <div class="card-desc">Flesch-Kincaid grade scoring, sentence complexity, and word count metrics — all in one pass.</div>
    <span class="card-tag">NLP-Powered</span>
  </div>
  <div class="card">
    <span class="card-icon">🧠</span>
    <div class="card-title">Niche Memory</div>
    <div class="card-desc">FAISS-powered memory that learns your content style over time, enabling comparison against your own established niche context.</div>
    <span class="card-tag">FAISS</span>
  </div>
  <div class="card">
    <span class="card-icon">📄</span>
    <div class="card-title">PDF Report Export</div>
    <div class="card-desc">Download branded, client-ready PDF reports showing scores, charts, improvement recommendations, and per-page breakdowns.</div>
    <span class="card-tag">Client Deliverable</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── SPOTLIGHT: CITATION ANALYZER ────────────────────────────────────────────
st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Featured Tool</div>', unsafe_allow_html=True)

st.markdown("""
<div class="spotlight">
  <div class="spotlight-corner"></div>
  <div class="spotlight-eyebrow">★ Primary Client Deliverable</div>
  <div class="spotlight-heading">AI Citation Analyzer<br>& Batch Audit Report</div>
  <p class="spotlight-desc">
    The tool you'll sell. Paste up to 10 client URLs, set a target topic, and get a
    full per-page breakdown of how likely each page is to be cited by AI systems
    like ChatGPT, Perplexity, and Google's AI Overviews.
  </p>
  <ul class="feature-checklist">
    <li>Batch analyze 5–10 pages in a single session</li>
    <li>Per-page scores: authority, structure, freshness, semantic clarity</li>
    <li>AI-citation probability score (GEO readiness)</li>
    <li>Actionable fix recommendations per page</li>
    <li>Download full branded PDF report for client delivery</li>
    <li>Comparison table: which pages need the most work</li>
  </ul>
  <a class="cta-primary" href="/ai_citation_analyzer" target="_self">→ Open Citation Analyzer</a>
</div>
""", unsafe_allow_html=True)

# ── HOW IT WORKS ────────────────────────────────────────────────────────────
st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Workflow</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">From URL to client report in minutes</div>', unsafe_allow_html=True)

st.markdown("""
<div class="steps" style="border:1px solid #1e2430; border-radius:4px; overflow:hidden; margin-top:1.5rem;">
  <div class="step">
    <div class="step-num">01 — INPUT</div>
    <div class="step-title">Paste URLs</div>
    <div class="step-desc">Add 5–10 client page URLs and a target SEO topic or keyword.</div>
  </div>
  <div class="step">
    <div class="step-num">02 — ANALYZE</div>
    <div class="step-title">AI Scoring</div>
    <div class="step-desc">BERT embeddings + Gemini AI evaluate each page across 5 dimensions.</div>
  </div>
  <div class="step">
    <div class="step-num">03 — REVIEW</div>
    <div class="step-title">Per-Page Breakdown</div>
    <div class="step-desc">See which pages are strong, which need fixing, with sentence-level detail.</div>
  </div>
  <div class="step">
    <div class="step-num">04 — EXPORT</div>
    <div class="step-title">PDF Report</div>
    <div class="step-desc">Download a branded, client-ready report. Send directly to your client.</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── FIVERR / PRICING ────────────────────────────────────────────────────────
st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Service Packages</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Audit tiers for every client</div>', unsafe_allow_html=True)

st.markdown("""
<div class="price-grid" style="margin-top:1.5rem;">
  <div class="price-card">
    <div class="price-tier">Starter</div>
    <div class="price-amount">$25<span> /audit</span></div>
    <p class="price-desc">Single article deep-dive</p>
    <ul class="price-features">
      <li>1 URL analyzed</li>
      <li>Semantic density score</li>
      <li>Sentence-level breakdown</li>
      <li>Basic PDF summary</li>
    </ul>
  </div>
  <div class="price-card featured">
    <div class="price-tier">★ Standard (Most Popular)</div>
    <div class="price-amount">$55<span> /audit</span></div>
    <p class="price-desc">Up to 5 pages, full report</p>
    <ul class="price-features">
      <li>5 URLs analyzed</li>
      <li>AI citation scoring (GEO)</li>
      <li>Per-page recommendations</li>
      <li>Branded PDF report</li>
      <li>Priority ranking table</li>
    </ul>
  </div>
  <div class="price-card">
    <div class="price-tier">Pro</div>
    <div class="price-amount">$95<span> /audit</span></div>
    <p class="price-desc">Full site section audit</p>
    <ul class="price-features">
      <li>10 URLs analyzed</li>
      <li>Competitor comparison</li>
      <li>Gemini AI rewrite suggestions</li>
      <li>Full branded PDF + charts</li>
      <li>Executive summary slide</li>
    </ul>
  </div>
</div>
""", unsafe_allow_html=True)

# ── FOOTER ──────────────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
  <span class="footer-brand">AiGeoPacific</span>
  <span class="footer-copy">AI SEO Intelligence · Built with BERT + Gemini · aigeopacific.streamlit.app</span>
</div>
""", unsafe_allow_html=True)