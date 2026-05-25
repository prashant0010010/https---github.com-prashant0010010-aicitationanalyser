import os
import io
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

import streamlit as st

# ── env / port (keep Vercel compat) ─────────────────────────────────────────
os.environ["STREAMLIT_SERVER_PORT"] = os.environ.get("PORT", "8501")
os.environ["STREAMLIT_SERVER_HEADLESS"] = "true"

# ── page config FIRST ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Semantic SEO Analyzer · AiGeoPacific",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── lazy imports (heavy) ──────────────────────────────────────────────────────
from modules.text_cleaner import clean_text
from modules.bert_analyzer import (
    get_sentence_embeddings,
    compute_semantic_density,
    compute_cosine_similarity,
    analyze_sentences,
    add_to_niche_memory,
    load_niche_memory,
    clear_niche_memory,
)
from modules.seo_report import (
    generate_simple_summary,
    save_report_as_pdf,
    generate_report,
)
from modules.readability_analyzer import analyze_readability
from modules.gemini_optimizer import rewrite_article_gemini_v2

# ── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] {
    background: #0d1017 !important;
    border-right: 1px solid #1e2430;
}
[data-testid="stSidebar"] * { color: #c8c6c0 !important; }
header[data-testid="stHeader"] { background: transparent !important; }

/* text areas & inputs */
textarea, input[type="text"],
[data-testid="stTextArea"] textarea,
[data-testid="stTextInput"] input {
    background: #0d1017 !important;
    color: #e8e6e0 !important;
    border: 1px solid #1e2430 !important;
    border-radius: 3px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.82rem !important;
}
[data-testid="stTextArea"] label,
[data-testid="stTextInput"] label { color: #7a7870 !important; font-size: 0.78rem !important; }

/* buttons */
.stButton button {
    background: #f5b800 !important;
    color: #0a0c10 !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 2px !important;
    letter-spacing: 0.04em;
    transition: background 0.18s;
}
.stButton button:hover { background: #ffd040 !important; }
.stButton button[kind="secondary"] {
    background: transparent !important;
    color: #9a9890 !important;
    border: 1px solid #2a2e3a !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.8rem !important;
}

/* expanders */
[data-testid="stExpander"] {
    border: 1px solid #1e2430 !important;
    background: #0d1017 !important;
    border-radius: 3px !important;
}
[data-testid="stExpander"] summary { color: #c8c6c0 !important; font-family: 'DM Mono', monospace !important; font-size: 0.82rem !important; }
[data-testid="stExpander"] p, [data-testid="stExpander"] li { color: #9a9890 !important; font-size: 0.88rem !important; }

/* metrics */
[data-testid="stMetric"] {
    background: #0d1017;
    border: 1px solid #1e2430;
    padding: 1rem 1.2rem;
    border-radius: 3px;
}
[data-testid="stMetricValue"] { color: #f5b800 !important; font-family: 'Syne', sans-serif !important; font-weight: 800 !important; }
[data-testid="stMetricLabel"] { color: #555c6e !important; font-family: 'DM Mono', monospace !important; font-size: 0.68rem !important; text-transform: uppercase; letter-spacing: 0.1em; }

/* dataframe */
[data-testid="stDataFrame"] { border: 1px solid #1e2430 !important; }
.stDataFrame th { background: #111620 !important; color: #f5b800 !important; font-family: 'DM Mono', monospace !important; font-size: 0.75rem !important; }
.stDataFrame td { color: #c8c6c0 !important; font-size: 0.8rem !important; }

/* alerts */
[data-testid="stAlert"] { border-radius: 3px !important; }

/* spinner */
[data-testid="stSpinner"] * { color: #f5b800 !important; }

/* markdown headings inside app */
.main h1, .main h2, .main h3 { font-family: 'Syne', sans-serif !important; color: #f0ede6 !important; }

/* custom components */
.page-eyebrow {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #f5b800;
    margin-bottom: 0.4rem;
}
.page-title {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 2rem;
    color: #f0ede6;
    margin: 0 0 0.4rem;
    line-height: 1.1;
}
.page-desc {
    font-size: 0.92rem;
    color: #7a7870;
    line-height: 1.65;
    max-width: 640px;
    margin-bottom: 1.8rem;
}
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #f5b800;
    margin: 1.8rem 0 0.3rem;
}
.sec-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.2rem;
    color: #f0ede6;
    margin: 0 0 1rem;
}
.result-block {
    border: 1px solid #1e2430;
    border-radius: 3px;
    background: #0d1017;
    padding: 1.4rem 1.6rem;
    margin: 0.6rem 0;
}
.sentence-row {
    padding: 0.5rem 0.8rem;
    border-left: 3px solid #1e2430;
    margin: 0.4rem 0;
    font-size: 0.86rem;
    line-height: 1.55;
    color: #c8c6c0;
}
.sentence-row.strong { border-left-color: #22c55e; background: rgba(34,197,94,0.04); }
.sentence-row.moderate { border-left-color: #f5b800; background: rgba(245,184,0,0.04); }
.sentence-row.weak { border-left-color: #ef4444; background: rgba(239,68,68,0.04); }
.score-tag {
    display: inline-block;
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    padding: 2px 8px;
    border-radius: 2px;
    margin-right: 6px;
    vertical-align: middle;
}
.tag-strong { background: rgba(34,197,94,0.12); color: #22c55e; border: 1px solid rgba(34,197,94,0.2); }
.tag-moderate { background: rgba(245,184,0,0.12); color: #f5b800; border: 1px solid rgba(245,184,0,0.2); }
.tag-weak { background: rgba(239,68,68,0.12); color: #ef4444; border: 1px solid rgba(239,68,68,0.2); }
.divider { border: none; border-top: 1px solid #1a1e28; margin: 2rem 0; }
</style>
""", unsafe_allow_html=True)

# ── Page header ──────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-eyebrow">AiGeoPacific · Core Engine</div>
<div class="page-title">Semantic Density & SEO Analyzer</div>
<p class="page-desc">
  Measure how semantically aligned your article is with a target keyword.
  Identify weak sentences, run AI rewrites, track niche memory, and export reports.
</p>
""", unsafe_allow_html=True)

st.sidebar.markdown("""
<div style="font-family:'DM Mono',monospace; font-size:0.7rem; color:#555c6e; letter-spacing:0.1em; text-transform:uppercase; padding:0.5rem 0 0.3rem;">
AiGeoPacific Tools
</div>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
for key in ["article_results", "density", "similarity", "readability_report",
            "improved_article", "original_sentences", "improved_sentences"]:
    if key not in st.session_state:
        st.session_state[key] = None

# ── INPUTS ────────────────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Inputs</div>', unsafe_allow_html=True)
col_a, col_b = st.columns([3, 2])
with col_a:
    article_text = st.text_area("Paste Article", height=220,
        placeholder="Paste your full article here…")
with col_b:
    target_text = st.text_area("Target SEO Topic / Competitor Text", height=220,
        placeholder="Enter target keyword or paste competitor content…")

# ── How-to interpret (collapsible) ───────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Score Guide</div>', unsafe_allow_html=True)

g1, g2, g3 = st.columns(3)
with g1:
    with st.expander(" Semantic Density"):
        st.markdown("""
**What it measures:** How tightly packed your article's meaning is around the target topic.

| Range | Rating |
|---|---|
| 0.71 – 1.00 | 🟢 Strong |
| 0.41 – 0.70 | 🟡 Moderate |
| 0.00 – 0.40 | 🔴 Weak |

Higher = more semantically aligned with the topic.
""")
with g2:
    with st.expander(" Cosine Similarity"):
        st.markdown("""
**What it measures:** How close your article's meaning is to the target keyword or competitor content.

| Range | Rating |
|---|---|
| 0.76 – 1.00 | 🟢 High relevance |
| 0.51 – 0.75 | 🟡 Medium relevance |
| 0.00 – 0.50 | 🔴 Low relevance |

Higher = better topical similarity.
""")
with g3:
    with st.expander(" Sentence Strength"):
        st.markdown("""
**What it measures:** Each sentence compared to your target topic using BERT embeddings.

| Range | Rating |
|---|---|
| 0.71 – 1.00 | 🟢 Strong — highly aligned |
| 0.41 – 0.70 | 🟡 Moderate — could improve |
| 0.00 – 0.40 | 🔴 Weak — needs rewriting |

Weak sentences usually lack LSI keywords or drift off-topic.
""")

# ── ANALYSIS BUTTONS ──────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Analysis Tools</div>', unsafe_allow_html=True)

b1, b2, b3, b4, b5 = st.columns(5)

run_analyze    = b1.button(" Analyze Article",        use_container_width=True)
run_sentences  = b2.button("Sentence Analysis",      use_container_width=True)
run_readability= b3.button(" Readability",            use_container_width=True)
run_add_mem    = b4.button(" Add to Memory",          use_container_width=True)
run_clear_mem  = b5.button(" Clear Memory",           use_container_width=True)

# ── ANALYZE ARTICLE ───────────────────────────────────────────────────────────
if run_analyze:
    if not article_text.strip() or not target_text.strip():
        st.warning("Please fill both fields.")
    else:
        with st.spinner("Computing embeddings…"):
            article_clean = clean_text(article_text)
            target_clean  = clean_text(target_text)
            _, embeddings = get_sentence_embeddings(article_clean)
            density    = compute_semantic_density(embeddings)
            similarity = compute_cosine_similarity(article_clean, target_clean)
            niche_embs = load_niche_memory()
            niche_sim  = "N/A"
            if niche_embs:
                niche_sim = f"{compute_cosine_similarity(article_clean, ' '.join([str(e) for e in niche_embs])):.4f}"
            st.session_state.density    = density
            st.session_state.similarity = similarity
            st.session_state.niche_sim  = niche_sim

if st.session_state.density is not None:
    st.markdown('<div class="sec-label">Results — Article Analysis</div>', unsafe_allow_html=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("Semantic Density",         f"{st.session_state.density:.4f}")
    m2.metric("Cosine Similarity",        f"{st.session_state.similarity:.4f}")
    m3.metric("Niche Memory Similarity",  st.session_state.get("niche_sim", "N/A"))

# ── SENTENCE ANALYSIS ─────────────────────────────────────────────────────────
if run_sentences:
    if not article_text.strip() or not target_text.strip():
        st.warning("Please fill both fields.")
    else:
        with st.spinner("Analyzing sentences…"):
            results = analyze_sentences(article_text, target_text)
            st.session_state.article_results    = results
            st.session_state.original_sentences = results

if st.session_state.article_results:
    results = st.session_state.article_results
    strong  = [r for r in results if r[1] >= 0.71]
    mod     = [r for r in results if 0.41 <= r[1] < 0.71]
    weak    = [r for r in results if r[1] < 0.41]

    st.markdown('<div class="sec-label">Results — Sentence Analysis</div>', unsafe_allow_html=True)
    sm, mm, wm = st.columns(3)
    sm.metric("🟢 Strong", len(strong))
    mm.metric("🟡 Moderate", len(mod))
    wm.metric("🔴 Weak", len(weak))

    st.markdown('<div class="sec-title" style="margin-top:1rem">Sentence Breakdown</div>', unsafe_allow_html=True)
    for i, (sentence, score, is_weak) in enumerate(results, 1):
        if score >= 0.71:
            tier, tag_cls, row_cls = "Strong",   "tag-strong",   "strong"
        elif score >= 0.41:
            tier, tag_cls, row_cls = "Moderate", "tag-moderate", "moderate"
        else:
            tier, tag_cls, row_cls = "Weak",     "tag-weak",     "weak"

        st.markdown(f"""
<div class="sentence-row {row_cls}">
  <span class="score-tag {tag_cls}">{score:.3f} · {tier}</span>
  {sentence}
</div>""", unsafe_allow_html=True)

# ── READABILITY ───────────────────────────────────────────────────────────────
if run_readability:
    if not article_text.strip():
        st.warning("Please paste an article.")
    else:
        with st.spinner("Analyzing readability…"):
            report = analyze_readability(article_text)
            st.session_state.readability_report = report

if st.session_state.readability_report:
    st.markdown('<div class="sec-label">Results — Readability</div>', unsafe_allow_html=True)
    st.markdown(f"""<div class="result-block"><pre style="color:#c8c6c0;font-size:0.82rem;font-family:'DM Mono',monospace;white-space:pre-wrap">{st.session_state.readability_report}</pre></div>""", unsafe_allow_html=True)

# ── MEMORY ────────────────────────────────────────────────────────────────────
if run_add_mem:
    if not article_text.strip():
        st.warning("Paste an article first.")
    else:
        add_to_niche_memory(article_text)
        st.success("✅ Article added to niche memory.")

if run_clear_mem:
    clear_niche_memory()
    st.success("🗑 Niche memory cleared.")

# ── REPORT SECTION ────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">Report Generation</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Export SEO Reports</div>', unsafe_allow_html=True)

rc1, rc2 = st.columns(2)

with rc1:
    run_report = st.button(" Generate SEO Report", use_container_width=True)
with rc2:
    run_full_report = st.button(" Generate & Download Report", use_container_width=True)

if run_report:
    if not article_text.strip() or not target_text.strip():
        st.warning("Please fill both fields.")
    else:
        with st.spinner("Building report…"):
            sentence_results = analyze_sentences(article_text, target_text)
            _, embeddings    = get_sentence_embeddings(clean_text(article_text))
            density          = compute_semantic_density(embeddings)
            similarity       = compute_cosine_similarity(article_text, target_text)
            img_bytes, summary_text = generate_report(sentence_results, density, similarity)

        st.markdown('<div class="sec-label" style="margin-top:1rem">SEO Report</div>', unsafe_allow_html=True)
        st.markdown(f"""<div class="result-block"><pre style="color:#c8c6c0;font-size:0.82rem;white-space:pre-wrap">{summary_text}</pre></div>""", unsafe_allow_html=True)
        img = Image.open(io.BytesIO(img_bytes.read()))
        st.image(img, caption="Sentence Similarity Chart", use_container_width=True)

if run_full_report:
    if not article_text.strip() or not target_text.strip():
        st.warning("Please fill both fields.")
    else:
        with st.spinner("Building full report…"):
            sentence_results = analyze_sentences(article_text, target_text)
            _, embeddings    = get_sentence_embeddings(clean_text(article_text))
            density          = compute_semantic_density(embeddings)
            similarity       = compute_cosine_similarity(article_text, target_text)
            summary          = generate_simple_summary(sentence_results, density, similarity)

        sentences = [(s if len(s) <= 80 else s[:77] + "...") for s, _, _ in sentence_results]
        scores    = [sc for _, sc, _ in sentence_results]

        st.markdown('<div class="sec-label" style="margin-top:1rem">Summary</div>', unsafe_allow_html=True)
        st.markdown(f"""<div class="result-block"><pre style="color:#c8c6c0;font-size:0.82rem;white-space:pre-wrap">{summary}</pre></div>""", unsafe_allow_html=True)

        if scores:
            fig, ax = plt.subplots(figsize=(8, max(3, len(scores) * 0.32)))
            fig.patch.set_facecolor("#0d1017")
            ax.set_facecolor("#0d1017")
            colors_list = ["#22c55e" if s >= 0.71 else "#f5b800" if s >= 0.41 else "#ef4444" for s in scores]
            ax.barh(range(len(scores)), scores, color=colors_list, align="center")
            ax.set_yticks(range(len(scores)))
            ax.set_yticklabels(sentences, color="#c8c6c0", fontsize=7)
            ax.set_xlabel("Cosine Similarity", color="#555c6e")
            ax.set_title("Sentence Similarity Scores", color="#f5b800", fontweight="bold")
            ax.set_xlim(0, 1)
            ax.tick_params(colors="#555c6e")
            for spine in ax.spines.values():
                spine.set_edgecolor("#1e2430")
            plt.tight_layout()
            st.pyplot(fig)
            plt.close()

            # Download button — BytesIO, not file save
            chart_buf = io.BytesIO()
            fig2, ax2 = plt.subplots(figsize=(8, max(3, len(scores) * 0.32)))
            fig2.patch.set_facecolor("#0d1017")
            ax2.set_facecolor("#0d1017")
            ax2.barh(range(len(scores)), scores, color=colors_list, align="center")
            ax2.set_yticks(range(len(scores)))
            ax2.set_yticklabels(sentences, color="#c8c6c0", fontsize=7)
            ax2.set_xlabel("Cosine Similarity", color="#555c6e")
            ax2.set_title("Sentence Similarity Scores", color="#f5b800", fontweight="bold")
            ax2.set_xlim(0, 1)
            plt.tight_layout()
            plt.savefig(chart_buf, format="png", facecolor="#0d1017")
            plt.close()
            chart_buf.seek(0)

            # Build downloadable PDF via reportlab if available, else text
            try:
                from reportlab.lib.pagesizes import A4
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, HRFlowable
                from reportlab.lib.styles import ParagraphStyle
                from reportlab.lib import colors as rlcolors
                from reportlab.lib.units import cm

                article_title = st.text_input("Article title for report:", "Untitled Article")
                pdf_buf = io.BytesIO()
                doc = SimpleDocTemplate(pdf_buf, pagesize=A4,
                    leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
                story = []
                C_ACC = rlcolors.HexColor("#f5b800")
                C_MID = rlcolors.HexColor("#555c6e")
                C_LT  = rlcolors.HexColor("#e8e6e0")
                story.append(Paragraph("AiGeoPacific", ParagraphStyle("brand", fontSize=18,
                    fontName="Helvetica-Bold", textColor=C_ACC, spaceAfter=4)))
                story.append(Paragraph("Semantic Density & SEO Report", ParagraphStyle("sub", fontSize=10,
                    fontName="Helvetica", textColor=C_MID, spaceAfter=14)))
                story.append(HRFlowable(width="100%", thickness=1, color=C_ACC, spaceAfter=14))
                story.append(Paragraph(article_title, ParagraphStyle("h1", fontSize=14,
                    fontName="Helvetica-Bold", textColor=C_LT, spaceAfter=10)))
                story.append(Paragraph(summary, ParagraphStyle("body", fontSize=9,
                    fontName="Helvetica", textColor=C_MID, leading=14, spaceAfter=16)))
                chart_buf.seek(0)
                story.append(RLImage(chart_buf, width=15*cm, height=max(5*cm, len(scores)*0.32*cm)))
                doc.build(story)
                pdf_buf.seek(0)
                st.download_button("⬇ Download PDF Report", data=pdf_buf,
                    file_name="AiGeoPacific_SEO_Report.pdf", mime="application/pdf",
                    type="primary", use_container_width=True)
            except ImportError:
                st.download_button("⬇ Download Summary (txt)", data=summary,
                    file_name="SEO_Report.txt", mime="text/plain", type="primary")

# ── AI REWRITE ────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">AI Content Optimization</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Gemini-Powered SEO Rewrite</div>', unsafe_allow_html=True)
st.markdown('<p class="page-desc" style="margin-bottom:1rem">Rewrite your article using Gemini AI to improve semantic alignment, LSI keyword density, and topical relevance.</p>', unsafe_allow_html=True)

# pre-compute original if inputs exist (without running analysis block)
if article_text.strip() and target_text.strip() and st.session_state.original_sentences is None:
    # lightweight — only runs if user hasn't already done sentence analysis
    pass  # we'll compute on demand below

run_rewrite = st.button(" Generate Semantically Improved Article", use_container_width=True)

if run_rewrite:
    if not article_text.strip():
        st.error("Paste an article first.")
    elif not target_text.strip():
        st.error("Enter a target SEO topic.")
    else:
        # Save original baseline
        with st.spinner("Analyzing original article…"):
            original_results = analyze_sentences(article_text, target_text)
            st.session_state.original_sentences = original_results

        with st.spinner("Optimizing with Gemini AI…"):
            improved = rewrite_article_gemini_v2(
                article_text,
                target_text.strip(),
                st.secrets.get("GEMINI_API_KEY")
            )
            st.session_state.improved_article = improved

        with st.spinner("Scoring improved article…"):
            improved_results = analyze_sentences(improved, target_text.strip())
            st.session_state.improved_sentences = improved_results

if st.session_state.improved_article:
    improved          = st.session_state.improved_article
    original_results  = st.session_state.original_sentences or []
    improved_results  = st.session_state.improved_sentences or []

    st.markdown('<div class="sec-label" style="margin-top:1rem">Optimized Article</div>', unsafe_allow_html=True)
    st.text_area("Improved Article", improved, height=300)

    # Metrics
    if improved_results:
        strong_i  = [s for s in improved_results if s[1] >= 0.71]
        mod_i     = [s for s in improved_results if 0.41 <= s[1] < 0.71]
        weak_i    = [s for s in improved_results if s[1] < 0.41]
        strong_o  = [s for s in original_results if s[1] >= 0.71]
        weak_o    = [s for s in original_results if s[1] < 0.41]

        st.markdown('<div class="sec-label" style="margin-top:1.2rem">Improvement Summary</div>', unsafe_allow_html=True)
        mi1, mi2, mi3, mi4 = st.columns(4)
        mi1.metric("🟢 Strong",   len(strong_i), delta=len(strong_i) - len(strong_o))
        mi2.metric("🟡 Moderate", len(mod_i))
        mi3.metric("🔴 Weak",     len(weak_i),   delta=-(len(weak_o) - len(weak_i)))
        mi4.metric("Total Sentences", len(improved_results))

        # Sentence scores for improved
        st.markdown('<div class="sec-label" style="margin-top:1.2rem">Improved Sentence Scores</div>', unsafe_allow_html=True)
        for i, (sentence, score, _) in enumerate(improved_results, 1):
            if score >= 0.71:
                tier, tag_cls, row_cls = "Strong",   "tag-strong",   "strong"
            elif score >= 0.41:
                tier, tag_cls, row_cls = "Moderate", "tag-moderate", "moderate"
            else:
                tier, tag_cls, row_cls = "Weak",     "tag-weak",     "weak"
            st.markdown(f"""
<div class="sentence-row {row_cls}">
  <span class="score-tag {tag_cls}">{score:.3f} · {tier}</span>
  {sentence}
</div>""", unsafe_allow_html=True)

    # Comparison table
    if original_results and improved_results:
        st.markdown('<div class="sec-label" style="margin-top:1.5rem">Before vs After Comparison</div>', unsafe_allow_html=True)
        min_len = min(len(original_results), len(improved_results))
        rows = []
        for i in range(min_len):
            old_s, old_sc, _ = original_results[i]
            new_s, new_sc, _ = improved_results[i]
            delta  = new_sc - old_sc
            status = "🟢 Improved" if delta > 0.005 else ("🔴 Declined" if delta < -0.005 else "⚪ Same")
            rows.append({
                "Old Score": round(old_sc, 3),
                "New Score": round(new_sc, 3),
                "Δ":         round(delta, 3),
                "Status":    status,
                "Old Sentence": old_s[:60] + ("…" if len(old_s) > 60 else ""),
                "New Sentence": new_s[:60] + ("…" if len(new_s) > 60 else ""),
            })
        df = pd.DataFrame(rows)[["Old Score", "New Score", "Δ", "Status", "Old Sentence", "New Sentence"]]
        st.dataframe(df, use_container_width=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("""
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;padding:0.5rem 0 1rem;">
  <span style="font-family:'Syne',sans-serif;font-weight:800;color:#f5b800;font-size:0.95rem;">AiGeoPacific</span>
  <span style="font-family:'DM Mono',monospace;font-size:0.65rem;color:#2a2e3a;letter-spacing:0.06em;">Semantic Density & SEO Analyzer · aigeopacific.streamlit.app</span>
</div>
""", unsafe_allow_html=True)