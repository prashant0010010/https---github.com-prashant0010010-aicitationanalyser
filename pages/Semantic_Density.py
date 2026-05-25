"""
Semantic Density — Deep Dive Page
AiGeoPacific · pages/3_🧬_Semantic_Density.py

Features:
  - Editorial content sections (top + bottom)
  - Multi-input tool: URL fetch / paste text / upload file
  - BERT sentence-level density scoring
  - Sentence heatmap visualization
  - Internal links to AI Citation Analyzer and main analyzer
  - Same dark editorial design system
"""

import os, io, re
import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Semantic Density — What It Is & How to Measure It · AiGeoPacific",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS (shared design system) ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"]  { background: #0d1017 !important; border-right: 1px solid #1e2430; }
[data-testid="stSidebar"] *{ color: #c8c6c0 !important; }
header[data-testid="stHeader"] { background: transparent !important; }

/* inputs */
textarea, input[type="text"],
[data-testid="stTextArea"] textarea,
[data-testid="stTextInput"] input {
    background: #0d1017 !important; color: #e8e6e0 !important;
    border: 1px solid #1e2430 !important; border-radius: 3px !important;
    font-family: 'DM Mono', monospace !important; font-size: 0.82rem !important;
}
[data-testid="stTextArea"] label,
[data-testid="stTextInput"] label,
[data-testid="stSelectbox"] label,
[data-testid="stRadio"] label      { color: #7a7870 !important; font-size: 0.78rem !important; }
[data-testid="stRadio"] div[role="radiogroup"] label { color: #c8c6c0 !important; font-size: 0.88rem !important; }

/* tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: #0d1017 !important;
    border-bottom: 1px solid #1e2430 !important;
    gap: 0 !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    color: #555c6e !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.08em !important;
    padding: 0.6rem 1.4rem !important;
    border-bottom: 2px solid transparent !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #f5b800 !important;
    border-bottom: 2px solid #f5b800 !important;
}
[data-testid="stTabs"] [data-baseweb="tab-panel"] {
    background: #0d1017 !important;
    border: 1px solid #1e2430 !important;
    border-top: none !important;
    padding: 1.4rem !important;
    border-radius: 0 0 3px 3px !important;
}

/* buttons */
.stButton button {
    background: #f5b800 !important; color: #0a0c10 !important;
    font-family: 'Syne', sans-serif !important; font-weight: 700 !important;
    border: none !important; border-radius: 2px !important;
    letter-spacing: 0.04em; transition: background 0.18s;
}
.stButton button:hover { background: #ffd040 !important; }

/* file uploader */
[data-testid="stFileUploader"] {
    background: #0d1017 !important; border: 1px dashed #2a2e3a !important;
    border-radius: 3px !important;
}
[data-testid="stFileUploader"] * { color: #7a7870 !important; }

/* expanders */
[data-testid="stExpander"] { border: 1px solid #1e2430 !important; background: #0d1017 !important; border-radius: 3px !important; }
[data-testid="stExpander"] summary { color: #f5b800 !important; font-family: 'DM Mono', monospace !important; font-size: 1.5rem !important; }

/* metrics */
[data-testid="stMetric"] { background: #0d1017; border: 1px solid #1e2430; padding: 1rem 1.2rem; border-radius: 3px; }
[data-testid="stMetricValue"] { color: #f5b800 !important; font-family:font-size: 2rem 'Syne', sans-serif !important; font-weight: 1000 !important; }
[data-testid="stMetricLabel"]  { color: #555c6e !important; font-family: 'DM Mono', monospace !important; font-size: 2rem !important; text-transform: uppercase; letter-spacing: 0.1em; }

/* progress bars */
[data-testid="stProgress"] > div > div { background: #f5b800 !important; }

/* ── editorial tokens ── */
.eyebrow  { font-family:'DM Mono',monospace; font-size:1.5rem; letter-spacing:0.18em; text-transform:uppercase; color:#f5b800; margin-bottom:0.35rem; }
.big-title { font-family:'Syne',sans-serif; font-weight:800; font-size:clamp(2rem,4vw,3rem); color:#f0ede6; margin:0 0 0.5rem; line-height:1.05; letter-spacing:-0.01em; }
.lead     { font-size:1.4rem; color:#7a7870; line-height:1.7; max-width:700px; margin-bottom:0; }
.sec-label{ font-family:'DM Mono',monospace; font-size:1rem; letter-spacing:0.16em; text-transform:uppercase; color:#f5b800; margin:2rem 0 0.3rem; }
.sec-title{ font-family:'Syne',sans-serif; font-weight:700; font-size:1.75rem; color:#f0ede6; margin:0 0 0.7rem; }
.body-p   { font-size:3rem; color:#7a7870; line-height:1.72; margin-bottom:0.9rem; }
.divider  { border:none; border-top:1px solid #1a1e28; margin:2.5rem 0; }

/* callout box */
.callout  { border:1px solid rgba(245,184,0,0.22); border-left:3px solid #f5b800; background:rgba(245,184,0,0.04); border-radius:3px; padding:1.1rem 1.4rem; margin:1rem 0; }
.callout p { font-size:1.5rem; color:#c0bdb5; line-height:1.65; margin:0; }

/* stat cards (inline) */
.stat-row { display:flex; gap:1px; background:#1e2430; border:1px solid #1e2430; border-radius:3px; overflow:hidden; margin:1.2rem 0; }
.stat-blk { flex:1; background:#0d1017; padding:1.1rem 1.3rem; }
.stat-num { font-family:'Syne',sans-serif; font-weight:800; font-size:2rem; color:#f5b800; line-height:1; }
.stat-lbl { font-family:'DM Mono',monospace; font-size:1rem; letter-spacing:0.1em; text-transform:uppercase; color:#3a4050; margin-top:0.3rem; }

/* comparison table */
.cmp-table { width:100%; border-collapse:collapse; font-size:1.3rem; margin:1rem 0; }
.cmp-table th { background:#111620; color:#f5b800; font-family:'DM Mono',monospace; font-size:1.2rem; letter-spacing:0.1em; text-transform:uppercase; padding:0.6rem 1rem; border:1px solid #1e2430; text-align:left; }
.cmp-table td { padding:0.6rem 1rem; border:1px solid #1e2430; color:#9a9890; vertical-align:top; line-height:1.5; }
.cmp-table tr:nth-child(even) td { background:#0d1017; }

/* tool wrapper */
.tool-wrap { border:1px solid rgba(245,184,0,0.2); border-radius:4px; background:#0d1017; padding:2rem; margin:1.5rem 0; }
.tool-eyebrow { font-family:'DM Mono',monospace; font-size:1rem; letter-spacing:0.16em; text-transform:uppercase; color:#f5b800; margin-bottom:0.4rem; }
.tool-title { font-family:'Syne',sans-serif; font-weight:800; font-size:1.9rem; color:#f0ede6; margin:0 0 0.3rem; }
.tool-desc  { font-size:1.3rem; color:#555c6e; line-height:1.6; margin-bottom:1.4rem; }

/* sentence heatmap rows */
.sent-row { padding:0.45rem 0.9rem; margin:0.3rem 0; border-radius:2px; font-size:1.32rem; line-height:1.55; color:#e8e6e0; border-left:3px solid transparent; }
.sent-strong   { border-left-color:#22c55e; background:rgba(34,197,94,0.06); }
.sent-moderate { border-left-color:#f5b800; background:rgba(245,184,0,0.06); }
.sent-weak     { border-left-color:#ef4444; background:rgba(239,68,68,0.06); }
.sent-score    { font-family:'DM Mono',monospace; font-size:1rem; margin-right:0.5rem; padding:2px 7px; border-radius:2px; vertical-align:middle; }
.ss-strong  { background:rgba(34,197,94,0.12); color:#22c55e; }
.ss-moderate{ background:rgba(245,184,0,0.12); color:#f5b800; }
.ss-weak    { background:rgba(239,68,68,0.12); color:#ef4444; }

/* internal link cards */
.ilink-row  { display:flex; gap:1rem; margin:1.2rem 0; flex-wrap:wrap; }
.ilink-card { flex:1; min-width:240px; border:1px solid #1e2430; border-radius:3px; background:#0d1017; padding:1.2rem 1.4rem; transition:border-color 0.2s; text-decoration:none; }
.ilink-card:hover { border-color:rgba(245,184,0,0.4); }
.ilink-icon  { font-size:1.9rem; margin-bottom:0.5rem; display:block; }
.ilink-name  { font-family:'Syne',sans-serif; font-weight:700; font-size:1.5rem; color:#e8e6e0; margin-bottom:0.3rem; }
.ilink-desc  { font-size:1.2rem; color:#555c6e; line-height:1.5; }
.ilink-arrow { font-family:'DM Mono',monospace; font-size:1rem; color:#f5b800; margin-top:0.6rem; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — HERO / INTRO
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="eyebrow">AiGeoPacific</div>
<div class="big-title">Semantic Density</div>
<p class="lead">
  The metric that separates content search engines trust from content they merely index.
  Semantic density measures how richly and cohesively ideas are woven through your text —
  not how often a keyword appears, but how deeply a topic is understood.
</p>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  THE TOOL
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="tool-wrap">
  <div class="tool-eyebrow">★ Interactive Tool</div>
  <div class="tool-title">Semantic Density Analyzer</div>
  <p class="tool-desc">
    Analyze any content — paste text, fetch a live URL, or upload a file.
    Get sentence-level heatmaps, density score, weak-sentence detection,
    and actionable recommendations.
  </p>
</div>
""", unsafe_allow_html=True)

# ── session state ─────────────────────────────────────────────────────────────
for k in ["sd_results", "sd_density", "sd_text_used", "sd_run"]:
    if k not in st.session_state:
        st.session_state[k] = None

# ── input mode tabs ───────────────────────────────────────────────────────────
tab_text, tab_url, tab_file = st.tabs([
    "  Paste Text",
    "  Fetch URL",
    "  Upload File",
])

input_text = ""

with tab_text:
    pasted = st.text_area(
        "Paste your article or content",
        height=240,
        placeholder="Paste any text — blog post, landing page copy, product description, press release…",
        key="sd_paste",
    )
    input_text = pasted if pasted.strip() else input_text

with tab_url:
    url_input = st.text_input(
        "Enter a page URL to fetch and analyze",
        placeholder="https://example.com/blog/your-article",
        key="sd_url",
    )
    if url_input.strip():
        st.caption("The page will be fetched when you click Analyze below.")
        input_text = f"__URL__{url_input.strip()}"

with tab_file:
    uploaded = st.file_uploader(
        "Upload a .txt or .md file",
        type=["txt", "md"],
        key="sd_file",
        help="Plain text or Markdown files only. Max 5 MB.",
    )
    if uploaded:
        try:
            file_text = uploaded.read().decode("utf-8", errors="ignore")
            input_text = file_text
            st.caption(f"✅ Loaded `{uploaded.name}` — {len(file_text):,} characters")
        except Exception as e:
            st.error(f"Could not read file: {e}")

# ── analysis config ───────────────────────────────────────────────────────────
st.markdown('<div style="height:0.8rem"></div>', unsafe_allow_html=True)
cfg1, cfg2, cfg3 = st.columns(3)
with cfg1:
    show_heatmap   = st.checkbox("Show sentence heatmap",   value=True)
with cfg2:
    show_weak      = st.checkbox("Highlight weak sentences", value=True)
with cfg3:
    show_chart     = st.checkbox("Show distribution chart",  value=True)

run_col, _ = st.columns([1, 3])
with run_col:
    run_sd = st.button(" Analyze Semantic Density", use_container_width=True)

# ── run analysis ──────────────────────────────────────────────────────────────
if run_sd:
    raw_input = input_text

    # resolve URL fetch
    if raw_input.startswith("__URL__"):
        url_to_fetch = raw_input[7:]
        try:
            import requests
            from bs4 import BeautifulSoup
            headers = {"User-Agent": "Mozilla/5.0 (compatible; AiGeoPacific-SD/1.0)"}
            resp = requests.get(url_to_fetch, headers=headers, timeout=12)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            raw_input = " ".join(soup.get_text(separator=" ").split())[:12000]
            st.success(f"✅ Fetched {url_to_fetch} — {len(raw_input):,} characters extracted")
        except Exception as e:
            st.error(f"Could not fetch URL: {e}")
            raw_input = ""

    if not raw_input.strip():
        st.warning("Please provide content via one of the three input methods.")
    else:
        try:
            from modules.text_cleaner import clean_text
            from modules.bert_analyzer import (
                get_sentence_embeddings,
                compute_semantic_density,
                analyze_sentences,
            )

            # split into sentences for heatmap
            sents_raw = re.split(r'(?<=[.!?])\s+', raw_input.strip())
            sents_raw = [s.strip() for s in sents_raw if len(s.strip()) > 20][:80]
            display_text = " ".join(sents_raw)

            with st.spinner("Computing BERT embeddings…"):
                clean = clean_text(display_text)
                _, embeddings = get_sentence_embeddings(clean)
                density = compute_semantic_density(embeddings)

            # per-sentence similarity (self-similarity against centroid)
            # We re-use analyze_sentences with text as both article and "target"
            # but for a standalone density view we compute against the full text centroid
            per_sent = []
            if len(sents_raw) > 1:
                with st.spinner("Scoring sentences…"):
                    # compute cosine of each sentence embedding vs mean embedding
                    emb_array = np.array(embeddings)  # shape (N, D)
                    centroid  = emb_array.mean(axis=0)
                    centroid_norm = centroid / (np.linalg.norm(centroid) + 1e-9)
                    for i, s in enumerate(sents_raw):
                        if i < len(emb_array):
                            e = emb_array[i]
                            e_norm = e / (np.linalg.norm(e) + 1e-9)
                            sim = float(np.dot(e_norm, centroid_norm))
                            sim = max(0.0, min(1.0, sim))
                            per_sent.append((s, sim))
                        else:
                            per_sent.append((s, 0.5))

            st.session_state.sd_density   = density
            st.session_state.sd_results   = per_sent
            st.session_state.sd_text_used = display_text
            st.session_state.sd_run       = True

        except ImportError:
            st.error("Could not import BERT modules. Make sure `modules/` is on your Python path.")
        except Exception as e:
            st.error(f"Analysis error: {e}")

# ── display results ───────────────────────────────────────────────────────────
if st.session_state.sd_run and st.session_state.sd_density is not None:
    density    = st.session_state.sd_density
    per_sent   = st.session_state.sd_results or []

    # headline score
    st.markdown('<div class="sec-label" style="margin-top:1.5rem">Analysis Results</div>', unsafe_allow_html=True)

    strong_s  = [s for s in per_sent if s[1] >= 0.71]
    mod_s     = [s for s in per_sent if 0.41 <= s[1] < 0.71]
    weak_s    = [s for s in per_sent if s[1] < 0.41]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Semantic Density Score", f"{density:.4f}")
    m2.metric("🟢 Strong Sentences",    len(strong_s))
    m3.metric("🟡 Moderate Sentences",  len(mod_s))
    m4.metric("🔴 Weak Sentences",      len(weak_s))

    # verdict banner
    if density >= 0.71:
        st.success(f"**🟢 Strong Semantic Density ({density:.3f})** — Your content demonstrates tight topical cohesion. Sentences cluster closely in the same semantic space. High AI-citation potential.")
    elif density >= 0.41:
        st.warning(f"**🟡 Moderate Semantic Density ({density:.3f})** — Content is generally focused but contains off-topic drifts or surface-level passages. Targeted improvements will raise authority signals.")
    else:
        st.error(f"**🔴 Weak Semantic Density ({density:.3f})** — Significant topic drift detected. Content is loosely connected and may be classified as thin or unfocused. Substantial rewriting recommended.")

    # ── distribution chart ────────────────────────────────────────────────────
    if show_chart and per_sent:
        scores_arr = [s[1] for s in per_sent]
        fig, ax = plt.subplots(figsize=(10, 2.2))
        fig.patch.set_facecolor("#0d1017")
        ax.set_facecolor("#0d1017")

        bar_colors = ["#22c55e" if s >= 0.71 else "#f5b800" if s >= 0.41 else "#ef4444"
                      for s in scores_arr]
        ax.bar(range(len(scores_arr)), scores_arr, color=bar_colors, width=0.85, alpha=0.9)
        ax.axhline(0.71, color="#22c55e", linewidth=0.8, linestyle="--", alpha=0.5)
        ax.axhline(0.41, color="#f5b800", linewidth=0.8, linestyle="--", alpha=0.5)
        ax.set_xlim(-0.5, len(scores_arr) - 0.5)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("Sentence index", color="#3a4050", fontsize=8)
        ax.set_ylabel("Similarity to centroid", color="#3a4050", fontsize=8)
        ax.set_title("Sentence-level Semantic Similarity Distribution", color="#f5b800",
                     fontsize=9, fontweight="bold", pad=8)
        ax.tick_params(colors="#3a4050", labelsize=7)
        for spine in ax.spines.values():
            spine.set_edgecolor("#1e2430")
        plt.tight_layout(pad=0.5)
        st.pyplot(fig)
        plt.close()

    # ── sentence heatmap ──────────────────────────────────────────────────────
    if show_heatmap and per_sent:
        st.markdown('<div class="sec-label" style="margin-top:1.2rem">Sentence Heatmap</div>', unsafe_allow_html=True)
        st.caption("Each sentence colored by its semantic similarity to the content's centroid. Weak sentences (red) are candidates for rewriting or removal.")
        for sent, score in per_sent:
            if score >= 0.71:
                row_cls, sc_cls, tier = "sent-strong",   "ss-strong",   "Strong"
            elif score >= 0.41:
                row_cls, sc_cls, tier = "sent-moderate", "ss-moderate", "Moderate"
            else:
                row_cls, sc_cls, tier = "sent-weak",     "ss-weak",     "Weak"
            display = sent if len(sent) <= 180 else sent[:177] + "…"
            st.markdown(f"""
<div class="sent-row {row_cls}">
  <span class="sent-score {sc_cls}">{score:.3f} · {tier}</span>{display}
</div>""", unsafe_allow_html=True)

    # ── weak sentence recommendations ─────────────────────────────────────────
    if show_weak and weak_s:
        st.markdown('<div class="sec-label" style="margin-top:1.4rem">Weak Sentences — Action Required</div>', unsafe_allow_html=True)
        st.caption(f"{len(weak_s)} sentence(s) scoring below 0.41 — these reduce your overall density. Consider rewriting them to include more topic-relevant entities and LSI keywords.")
        for sent, score in sorted(weak_s, key=lambda x: x[1])[:15]:
            st.markdown(f"""
<div style="border:1px solid rgba(239,68,68,0.3);border-left:3px solid #ef4444;background:rgba(239,68,68,0.04);border-radius:3px;padding:0.7rem 1rem;margin:0.4rem 0;font-size:0.84rem;color:#c8c6c0;line-height:1.55">
  <span style="font-family:'DM Mono',monospace;font-size:0.68rem;color:#ef4444;margin-right:0.5rem">{score:.3f}</span>{sent[:200]}
</div>""", unsafe_allow_html=True)

    # ── internal links prompt ─────────────────────────────────────────────────
    st.markdown('<div class="sec-label" style="margin-top:1.6rem">Next Steps</div>', unsafe_allow_html=True)
    st.markdown("""
<div class="ilink-row">
  <a class="ilink-card" href="/ai_citation_analyzer" target="_self">
    <span class="ilink-icon"></span>
    <div class="ilink-name">AI Citation Analyzer</div>
    <div class="ilink-desc">Now that you have your density score, audit the same URL for citation quality, authority signals, and GEO readiness. Get a client-ready PDF report.</div>
    <div class="ilink-arrow"> Run Citation Audit</div>
  </a>
  <a class="ilink-card" href="/" target="_self">
    <span class="ilink-icon"></span>
    <div class="ilink-name">Full Semantic SEO Analyzer</div>
    <div class="ilink-desc">Compare your article against a target keyword or competitor text. Get sentence-level scoring, Gemini AI rewrites, and downloadable reports.</div>
    <div class="ilink-arrow"> Open Analyzer</div>
  </a>
</div>
""", unsafe_allow_html=True)

elif not st.session_state.sd_run:
    # empty state
    st.markdown("""
<div style="border:1px dashed #1e2430;border-radius:4px;padding:2.5rem 2rem;text-align:center;color:#3a3e4a;margin-top:0.5rem;">
  <div style="font-size:2rem;margin-bottom:0.7rem"></div>
  <div style="font-family:'DM Mono',monospace;font-size:0.78rem;letter-spacing:0.1em;text-transform:uppercase">
    Choose an input method above and click Analyze Semantic Density
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ── Quick stat strip ──────────────────────────────────────────────────────────
st.markdown("""
<div class="stat-row">
  <div class="stat-blk">
    <div class="stat-num">768</div>
    <div class="stat-lbl">dimensions BERT uses to encode meaning</div>
  </div>
  <div class="stat-blk">
    <div class="stat-num">≥0.71</div>
    <div class="stat-lbl">score for strong semantic cohesion</div>
  </div>
  <div class="stat-blk">
    <div class="stat-num">3–5×</div>
    <div class="stat-lbl">more likely to be cited by AI systems</div>
  </div>
  <div class="stat-blk">
    <div class="stat-num">0.25–0.35</div>
    <div class="stat-lbl">target entity salience ratio for authority</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── What is semantic density ──────────────────────────────────────────────────
col_intro, col_aside = st.columns([3, 2])

with col_intro:
    st.markdown('<div class="sec-label">The Concept</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">What is Semantic Density — really?</div>', unsafe_allow_html=True)
    st.markdown("""
<p class="body-p">
  Semantic density is not keyword density with a new name. Where keyword density asks
  <em>"how often does this word appear?"</em>, semantic density asks
  <em>"how deeply does this content understand its topic?"</em>
  It measures the richness, diversity, and thematic coherence of a text —
  quantifying whether ideas cluster tightly in the same semantic neighborhood
  or drift loosely across unrelated territories.
</p>
<p class="body-p">
  At a technical level, every sentence in your content is converted into a
  high-dimensional numerical vector using transformer models (BERT, Sentence-BERT).
  Semantic density is the average pairwise cosine similarity between all those vectors.
  A score near 1.0 means every sentence lives in the same conceptual space.
  A score near 0.0 means the article meanders with no coherent thread.
</p>
<p class="body-p">
  This matters because modern search engines — and AI systems like ChatGPT,
  Perplexity, and Google's AI Overviews — parse content exactly this way.
  They do not read words; they navigate vector spaces. Content that clusters
  tightly in the right semantic neighborhood gets cited, surfaced, and trusted.
  Content that doesn't gets ignored, regardless of how long or keyword-rich it is.
</p>
""", unsafe_allow_html=True)

with col_aside:
    st.markdown('<div class="sec-label" style="margin-top:0">Quick Reference</div>', unsafe_allow_html=True)
    for label, rng, color, desc in [
        ("🟢 Strong",   "0.71 – 1.00", "#22c55e", "Tight topical cohesion. Sentences build on each other and orbit the same core concept. Signals genuine expertise."),
        ("🟡 Moderate", "0.41 – 0.70", "#f5b800", "Generally focused but with off-topic drifts or surface-level coverage. Improvable with deeper entity expansion."),
        ("🔴 Weak",     "0.00 – 0.40", "#ef4444", "Loosely connected ideas. Topic drift is significant. High risk of thin-content classification and low AI-citation probability."),
    ]:
        st.markdown(f"""
<div style="border:1px solid #1e2430;border-left:3px solid {color};border-radius:3px;background:#0d1017;padding:1rem 1.2rem;margin-bottom:0.7rem;">
  <div style="font-family:'Syne',sans-serif;font-weight:700;font-size:0.92rem;color:#e8e6e0;margin-bottom:0.2rem;">{label} <span style="font-family:'DM Mono',monospace;font-size:0.75rem;color:{color}">{rng}</span></div>
  <div style="font-size:0.82rem;color:#7a7870;line-height:1.55">{desc}</div>
</div>""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — KEYWORD DENSITY vs SEMANTIC DENSITY
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">The Shift</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Keyword Density is dead. Here\'s what replaced it.</div>', unsafe_allow_html=True)
st.markdown("""
<p class="body-p">
  For the first decade of SEO, keyword density was the primary optimization lever.
  Repeat your target phrase enough times — ideally between 1–3% of total word count —
  and you signaled relevance to a crawler that matched strings, not meanings.
  AltaVista, early Google, and their contemporaries were essentially pattern-matching engines.
</p>
<p class="body-p">
  That era ended definitively with Google's Hummingbird update (2013), accelerated by
  RankBrain (2015), and completed by BERT (2019) and MUM (2021). Each update pushed the
  algorithm further from lexical matching and deeper into semantic understanding.
  Today, a page that mentions "digital marketing strategies" exactly 14 times but never
  discusses social media campaigns, conversion funnels, or audience segmentation
  will rank below a page that mentions the phrase twice but demonstrates genuine depth.
</p>
""", unsafe_allow_html=True)

st.markdown("""
<table class="cmp-table">
  <thead>
    <tr>
      <th>Dimension</th>
      <th>Keyword Density (Legacy)</th>
      <th>Semantic Density (Modern)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong style="color:#e8e6e0">Primary metric</strong></td>
      <td>Frequency % of exact-match strings</td>
      <td>Richness and diversity of related entities and concepts</td>
    </tr>
    <tr>
      <td><strong style="color:#e8e6e0">Algorithmic basis</strong></td>
      <td>Statistical co-occurrence, pattern matching</td>
      <td>Neural networks, transformer models, vector embeddings</td>
    </tr>
    <tr>
      <td><strong style="color:#e8e6e0">Intent focus</strong></td>
      <td>Surface-level matching of typed queries</td>
      <td>Satisfaction of deeper intent behind the search journey</td>
    </tr>
    <tr>
      <td><strong style="color:#e8e6e0">SEO risk</strong></td>
      <td>High — keyword stuffing, thin content penalties</td>
      <td>Low — rewards natural, authoritative communication</td>
    </tr>
    <tr>
      <td><strong style="color:#e8e6e0">AI citation potential</strong></td>
      <td>None — AI systems don't use keyword frequency</td>
      <td>High — dense content is 3–5× more likely to be cited verbatim</td>
    </tr>
  </tbody>
</table>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — HOW IT'S COMPUTED
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Under the Hood</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">How Semantic Density is calculated</div>', unsafe_allow_html=True)

how_col1, how_col2 = st.columns([3, 2])
with how_col1:
    st.markdown("""
<p class="body-p">
  The calculation begins with BERT (Bidirectional Encoder Representations from Transformers),
  specifically Sentence-BERT — a variant fine-tuned to produce semantically meaningful
  sentence-level embeddings. Unlike word2vec or TF-IDF, which treat words in isolation,
  BERT's bidirectional architecture reads each word in the context of every other word
  in the sentence simultaneously.
</p>
<p class="body-p">
  Each sentence in your content is converted into a 768-dimensional vector. These vectors
  are numerical coordinates in a high-dimensional semantic space — geometrically, sentences
  about similar topics will cluster close together, while off-topic sentences will sit
  far from the group.
</p>
<p class="body-p">
  Semantic density is the <strong style="color:#e8e6e0">average pairwise cosine similarity</strong>
  between all sentence vectors. Cosine similarity measures the angle between two vectors:
  1.0 means identical direction (same meaning), 0.0 means perpendicular (unrelated).
  Averaging this across all pairs gives the overall cohesion score for your content.
</p>
""", unsafe_allow_html=True)

with how_col2:
    st.markdown("""
<div style="border:1px solid #1e2430;border-radius:3px;background:#0d1017;padding:1.4rem;font-family:'DM Mono',monospace;font-size:0.78rem;line-height:1.8;color:#555c6e;">
<span style="color:#f5b800"># Step 1 — embed each sentence</span>
embeddings = BERT.encode(sentences)
<br><br>
<span style="color:#f5b800"># Step 2 — compute cosine similarity</span>
<span style="color:#c8c6c0">for</span> i <span style="color:#c8c6c0">in</span> range(N):
  <span style="color:#c8c6c0">for</span> j <span style="color:#c8c6c0">in</span> range(i+1, N):
    sim = cosine(emb[i], emb[j])
    scores.append(sim)
<br><br>
<span style="color:#f5b800"># Step 3 — average = density</span>
density = mean(scores)
<br><br>
<span style="color:#f5b800"># Step 4 — interpret</span>
<span style="color:#22c55e">if</span> density >= 0.71: Strong
<span style="color:#f5b800">elif</span> density >= 0.41: Moderate
<span style="color:#ef4444">else</span>: Weak
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 4 — ADVANCED METRICS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Advanced Framework</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Beyond the score — the full semantic analysis stack</div>', unsafe_allow_html=True)
st.markdown("""
<p class="body-p">
  A single density score is a useful headline, but a complete semantic analysis requires
  a suite of complementary metrics. Here are the six dimensions that together define
  true content quality in the modern search landscape.
</p>
""", unsafe_allow_html=True)

metrics_data = [
    ("Entity Salience Ratio (ESR)", "0.25–0.35 target",
     "Quantifies how central the primary topic entity is relative to all entities on the page. "
     "An ESR above 0.25 indicates the page is genuinely about its stated topic. "
     "Low ESR is the primary cause of 'topic drift' — pages that discuss everything and own nothing."),
    ("Semantic Completeness Score", ">0.80 (80% coverage)",
     "Measures what fraction of the 'required entity set' — derived from top-ranking competitor pages — "
     "your content covers. Formula: entities_present / entities_required. "
     "Pages below 0.80 are missing subtopics that search engines expect to see, reducing topical authority."),
    ("Information Gain Score", "Higher than top 3 competitors",
     "Derived from Google's patent on 'contextual estimation of link information gain'. "
     "Measures whether your content adds new data, expert quotes, or perspectives not found in "
     "the top 10 ranking pages. Low information gain = content displacement rather than value addition."),
    ("Semantic Weight Distribution", "Top 25% of DOM",
     "Not all positions carry equal semantic weight. Entities mentioned in H1, title, "
     "and the first 300 characters carry significantly more weight for entity recognition "
     "than those in footers. Strong content front-loads its most important entities."),
    ("Coverage Score (Entity Gap)", "Compare vs top 10 SERP",
     "A gap analysis comparing entities present on your page vs those on top-ranking pages. "
     "Missing entities represent specific improvements — not generic rewrites. "
     "This is the metric that makes AI content recommendations actually actionable."),
    ("GEO Readiness (AI-Citation Score)", "Direct-answer density",
     "Generative Engine Optimization measures how likely your content is to be cited verbatim "
     "by AI systems. Pages with clear definitions, FAQ blocks, and direct-answer passages "
     "are 3–5× more likely to appear in AI-generated responses. Pairs directly with our Citation Analyzer."),
]

mc1, mc2 = st.columns(2)
for i, (name, target, desc) in enumerate(metrics_data):
    col = mc1 if i % 2 == 0 else mc2
    with col:
        st.markdown(f"""
<div style="border:1px solid #1e2430;border-radius:3px;background:#0d1017;padding:1.3rem 1.5rem;margin-bottom:0.8rem;">
  <div style="font-family:'Syne',sans-serif;font-weight:700;font-size:0.92rem;color:#e8e6e0;margin-bottom:0.2rem">{name}</div>
  <div style="font-family:'DM Mono',monospace;font-size:0.68rem;color:#f5b800;margin-bottom:0.6rem">{target}</div>
  <div style="font-size:0.83rem;color:#7a7870;line-height:1.6">{desc}</div>
</div>""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — SEMANTIC DENSITY FOR AI / LLMs
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">The AI Angle</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Why Semantic Density determines AI citation — not just search ranking</div>', unsafe_allow_html=True)

ai_col1, ai_col2 = st.columns([2, 3])
with ai_col1:
    st.markdown("""
<div class="callout">
  <p>
    AI systems like ChatGPT, Perplexity, and Google AI Overviews don't retrieve pages —
    they retrieve <strong>passages</strong>. A semantically dense passage is far more likely
    to be surfaced as a direct answer because it contains a self-contained, coherent cluster
    of relevant information that the AI can extract without ambiguity.
  </p>
</div>
<div class="callout" style="margin-top:0.8rem">
  <p>
    Research from Cognizant AI Labs shows that LLMs generate more reliable responses when
    outputs fall within a dense cluster of semantically similar source content.
    Sparse, loosely-connected content produces hallucination-prone outputs —
    the AI fills the gaps with invented detail.
  </p>
</div>
""", unsafe_allow_html=True)

with ai_col2:
    st.markdown("""
<p class="body-p">
  The framework that governs AI citation is sometimes called the
  <strong style="color:#e8e6e0">EAV-E formula</strong>:
  <strong style="color:#f5b800">Entity  Attribute  Value  Evidence</strong>.
  A page about "technical SEO for SaaS" needs to not just mention the entity (technical SEO),
  but define its key attributes (crawlability, Core Web Vitals, site architecture),
  quantify values (load time under 2.5s, crawl budget ratios), and provide evidence
  (case studies, cited research, measured outcomes).
</p>
<p class="body-p">
  Pages that follow EAV-E naturally achieve high semantic density because every sentence
  is doing meaningful work — advancing the argument, adding measurable detail, or
  providing verification. There are no filler sentences, no vague transitions,
  no generic calls to action diluting the semantic core.
</p>
<p class="body-p">
  This is why semantic density and AI-citation readiness are deeply linked metrics.
  The Citation Analyzer measures the citation infrastructure of your content
  (external links, authority sources, placement). Semantic density measures the
  conceptual infrastructure. Together they form a complete picture of
  content that AI systems will trust, surface, and cite.
</p>
""", unsafe_allow_html=True)

# CTA to Citation Analyzer
st.markdown("""
<div style="border:1px solid rgba(245,184,0,0.25);border-radius:4px;background:linear-gradient(135deg,#0d1017 60%,rgba(245,184,0,0.04) 100%);padding:2rem 2.2rem;margin:1.5rem 0;position:relative;overflow:hidden;">
  <div style="position:absolute;top:0;right:0;width:100px;height:100px;background:radial-gradient(circle at top right,rgba(245,184,0,0.12) 0%,transparent 70%)"></div>
  <div style="font-family:'DM Mono',monospace;font-size:0.67rem;letter-spacing:0.16em;text-transform:uppercase;color:#f5b800;margin-bottom:0.5rem">★ Recommended Next Step</div>
  <div style="font-family:'Syne',sans-serif;font-weight:800;font-size:1.25rem;color:#f0ede6;margin-bottom:0.6rem">Audit your citations alongside your semantic score</div>
  <p style="font-size:0.88rem;color:#7a7870;line-height:1.65;max-width:580px;margin-bottom:1.2rem">
    A high semantic density score tells you <em>how well</em> your content covers its topic.
    The AI Citation Analyzer tells you <em>how well</em> your content cites evidence for its claims.
    Run both to get the complete picture — and a client-ready PDF report.
  </p>
  <a href="/ai_citation_analyzer" target="_self" style="display:inline-block;font-family:'Syne',sans-serif;font-weight:700;font-size:0.9rem;background:#f5b800;color:#0a0c10;padding:0.7rem 1.8rem;border-radius:2px;text-decoration:none;letter-spacing:0.04em"> Open AI Citation Analyzer</a>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 6 — PRACTICAL IMPROVEMENT GUIDE
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Improvement Guide</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">How to increase semantic density — practically</div>', unsafe_allow_html=True)

st.markdown("""
<p class="body-p">
  Improving semantic density is not about adding more words. It is about increasing the
  <em>informational yield per sentence</em>. Each sentence should either introduce a new
  entity related to the core topic, qualify an existing entity with an attribute or value,
  or provide evidence that anchors a claim. Here is what that looks like in practice.
</p>
""", unsafe_allow_html=True)

tips = [
    ("Replace vague transitions with entity-specific bridges",
     "Instead of 'This is also important for your strategy', write "
     "'Core Web Vitals directly influence crawl budget allocation, which in turn affects "
     "how frequently your most important product pages are re-indexed.' "
     "Every word carries semantic payload."),
    ("Use the LSI keyword cluster — not the keyword itself",
     "For a page about 'content marketing', sentences about 'editorial calendar management', "
     "'audience segmentation by intent', and 'conversion funnel content mapping' all build "
     "semantic density without repeating the primary phrase once."),
    ("Anchor every bold claim to a measurable value",
     "The EAV-E formula demands evidence. 'Semantic density improves rankings' is a weak sentence. "
     "'Pages with semantic density scores above 0.71 showed a 34% improvement in featured snippet "
     "acquisition over 6 months (Moz, 2023)' is a strong sentence that contributes to density and authority."),
    ("Front-load entities in your introduction",
     "The first 300 characters carry significantly more semantic weight than body paragraphs. "
     "Your introduction should establish the primary entity, its most important attribute, "
     "and a signal of the value the page provides — all within the first two sentences."),
    ("Remove or rewrite sentences below 0.41 similarity",
     "The heatmap above shows you exactly which sentences to target. "
     "Low-scoring sentences are semantic 'dead weight' — they don't reinforce the topic "
     "and actively drag your overall score down. Rewrite them with topic-relevant entities "
     "or cut them entirely."),
    ("Build semantic richness through entity relationships",
     "A high-density page doesn't just mention entities — it defines relationships between them. "
     "'Core Web Vitals affect crawl budget' is richer than 'Core Web Vitals are important'. "
     "Relationship-building sentences dramatically increase pairwise cosine similarity across the document."),
]

for i, (title, body) in enumerate(tips):
    with st.expander(f"{i+1}. {title}"):
        st.markdown(f'<p class="body-p" style="margin:0">{body}</p>', unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 7 — FAQ
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">FAQ</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Frequently Asked Questions</div>', unsafe_allow_html=True)

faqs = [
    ("What is semantic density?",
     "Semantic density measures how tightly connected the ideas in a piece of content are, "
     "using BERT embeddings to quantify topical cohesion. Unlike keyword density (which counts "
     "word frequency), semantic density measures whether sentences cluster in the same semantic "
     "space — whether every part of the content is genuinely contributing to the same topic."),
    ("How is semantic density different from keyword density?",
     "Keyword density is a legacy metric that counts how often a specific word appears. "
     "It was useful when search engines matched strings. Modern search engines use vector embeddings — "
     "they understand meaning, not just words. Semantic density measures meaning-level coherence, "
     "which is what actually influences rankings and AI citation in 2024 and beyond."),
    ("What score should I aim for?",
     "A score of 0.71 or above indicates strong topical cohesion. 0.41–0.70 is moderate and improvable. "
     "Below 0.41 indicates significant topic drift that requires content restructuring. "
     "Note: very short texts (under 5 sentences) may score artificially high — aim for meaningful "
     "content of 500+ words for an accurate density reading."),
    ("How does this tool calculate the score?",
     "Each sentence is encoded into a 768-dimensional vector using Sentence-BERT. "
     "The tool then computes the average pairwise cosine similarity between all sentence vectors — "
     "this average is the semantic density score. Individual sentence scores shown in the heatmap "
     "represent each sentence's similarity to the content's centroid (mean vector)."),
    ("What data or file types can I analyze?",
     "The tool accepts three input types: pasted text, a live URL (the page is fetched and its "
     "main text content extracted), or a plain text (.txt) or Markdown (.md) file upload. "
     "HTML, PDF, and Word formats are not currently supported in this tool — "
     "use plain text copy/paste for those formats."),
    ("How does semantic density relate to AI citation (GEO)?",
     "They are complementary metrics. Semantic density measures whether your content is conceptually "
     "coherent. AI citation readiness (GEO) measures whether your content is structurally formatted "
     "for machine extraction — direct answers, FAQ blocks, defined entities. "
     "High-performing content needs both. Use the AI Citation Analyzer (linked above) to "
     "audit the citation layer alongside this density score."),
    ("Can I use this tool for competitor analysis?",
     "Yes. Paste a competitor URL in the URL fetch tab to score their content. "
     "Comparing your score against theirs reveals the semantic gap — and the specific sentences "
     "where their content clusters more tightly around the topic than yours."),
]

for q, a in faqs:
    with st.expander(q):
        st.markdown(f'<p class="body-p" style="margin:0">{a}</p>', unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  INTERNAL LINKS FOOTER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Explore More Tools</div>', unsafe_allow_html=True)
st.markdown("""
<div class="ilink-row">
  <a class="ilink-card" href="/ai_citation_analyzer" target="_self">
    <span class="ilink-icon"></span>
    <div class="ilink-name">AI Citation Analyzer</div>
    <div class="ilink-desc">Batch audit 5–10 URLs for citation quality, authority signals, GEO readiness, and unsupported claims. Generate a branded client PDF report.</div>
    <div class="ilink-arrow"> Primary Client Tool</div>
  </a>
  <a class="ilink-card" href="/" target="_self">
    <span class="ilink-icon"></span>
    <div class="ilink-name">Semantic SEO Analyzer</div>
    <div class="ilink-desc">Compare your article against a specific target keyword or competitor text. Get sentence scoring, Gemini AI rewrites, and before/after comparison.</div>
    <div class="ilink-arrow"> Core Engine</div>
  </a>
  <a class="ilink-card" href="/Home" target="_self">
    <span class="ilink-icon"></span>
    <div class="ilink-name">AiGeoPacific Home</div>
    <div class="ilink-desc">Overview of all tools, service packages, and how to get a full AI SEO audit delivered as a client report.</div>
    <div class="ilink-arrow"> See All Tools</div>
  </a>
</div>
""", unsafe_allow_html=True)

# ── Page footer ───────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("""
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;padding:0.5rem 0 1rem">
  <span style="font-family:'Syne',sans-serif;font-weight:800;color:#f5b800;font-size:0.95rem">AiGeoPacific</span>
  <span style="font-family:'DM Mono',monospace;font-size:0.65rem;color:#2a2e3a;letter-spacing:0.06em">Semantic Density Deep Dive · aigeopacific.streamlit.app</span>
</div>
""", unsafe_allow_html=True)