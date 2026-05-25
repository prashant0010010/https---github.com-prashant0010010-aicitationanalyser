"""
2_AI_Citation_Analyzer.py — AiGeoPacific v3
All 8 report fixes applied. Imports from citation_engine.py (same directory).
"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd

st.set_page_config(
    page_title="AI Citation Analyzer · AiGeoPacific",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

html,body,[data-testid="stAppViewContainer"]{background:#0a0c10!important;color:#e8e6e0!important;font-family:'DM Sans',sans-serif}
[data-testid="stSidebar"]{background:#0d1017!important;border-right:1px solid #1e2430}
[data-testid="stSidebar"] *{color:#c8c6c0!important}
header[data-testid="stHeader"]{background:transparent!important}

textarea,input[type="text"],[data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input{
    background:#0d1017!important;color:#e8e6e0!important;border:1px solid #1e2430!important;
    border-radius:3px!important;font-family:'DM Mono',monospace!important;font-size:0.85rem!important}
[data-testid="stTextArea"] label,[data-testid="stTextInput"] label,
[data-testid="stSelectbox"] label,[data-testid="stCheckbox"] label{
    color:#9a9890!important;font-size:0.84rem!important;font-weight:500!important}
[data-testid="stSelectbox"] div,[data-testid="stSelectbox"] span{color:#e8e6e0!important}

.stButton button{background:#f5b800!important;color:#0a0c10!important;font-family:'Syne',sans-serif!important;
    font-weight:700!important;border:none!important;border-radius:2px!important;
    letter-spacing:.04em;font-size:0.9rem!important}
.stButton button:hover{background:#ffd040!important}

[data-testid="stExpander"]{border:1px solid #1e2430!important;background:#0d1017!important;border-radius:3px!important}
[data-testid="stExpander"] summary{color:#f5b800!important;font-family:'DM Mono',monospace!important;font-size:0.82rem!important}
[data-testid="stExpander"] p,[data-testid="stExpander"] li{font-size:0.9rem!important;line-height:1.65!important}

[data-testid="stMetric"]{background:#0d1017;border:1px solid #1e2430;padding:1rem 1.3rem;border-radius:3px}
[data-testid="stMetricValue"]{color:#f5b800!important;font-family:'Syne',sans-serif!important;font-weight:800!important;font-size:1.5rem!important}
[data-testid="stMetricLabel"]{color:#7a7870!important;font-family:'DM Mono',monospace!important;font-size:0.7rem!important;text-transform:uppercase;letter-spacing:.1em}

[data-testid="stProgress"]>div>div{background:#f5b800!important}
[data-testid="stDataFrame"]{border:1px solid #1e2430!important}
.stDataFrame th{background:#111620!important;color:#f5b800!important;font-family:'DM Mono',monospace!important;font-size:0.78rem!important}

.eyebrow{font-family:'DM Mono',monospace;font-size:0.7rem;letter-spacing:.18em;text-transform:uppercase;color:#f5b800;margin-bottom:.4rem}
.hero-title{font-family:'Syne',sans-serif;font-weight:800;font-size:clamp(1.9rem,4vw,2.6rem);color:#f0ede6;margin:0 0 .5rem;line-height:1.06}
.hero-lead{font-size:1rem;color:#7a7870;line-height:1.72;max-width:680px;margin-bottom:1.4rem}
.sec-label{font-family:'DM Mono',monospace;font-size:0.7rem;letter-spacing:.16em;text-transform:uppercase;color:#f5b800;margin:1.8rem 0 .3rem}
.sec-title{font-family:'Syne',sans-serif;font-weight:700;font-size:1.25rem;color:#f0ede6;margin:0 0 .6rem}
.body-p{font-size:0.95rem;color:#7a7870;line-height:1.7;margin-bottom:.8rem}
.divider{border:none;border-top:1px solid #1a1e28;margin:2.5rem 0}

.stat-strip{display:flex;gap:1px;background:#1e2430;border:1px solid #1e2430;border-radius:3px;overflow:hidden;margin:1rem 0}
.stat-blk{flex:1;background:#0d1017;padding:1.1rem 1.3rem}
.stat-num{font-family:'Syne',sans-serif;font-weight:800;font-size:1.8rem;color:#f5b800;line-height:1}
.stat-lbl{font-family:'DM Mono',monospace;font-size:0.62rem;letter-spacing:.1em;text-transform:uppercase;color:#3a4050;margin-top:.3rem}

.pcfg-card{border:1px solid #1e2430;border-radius:4px;background:#0d1017;padding:1.4rem 1.6rem;margin-bottom:.8rem}
.pcfg-card.configured{border-left:3px solid #22c55e}
.pcfg-card.partial{border-left:3px solid #f5b800}
.pcfg-card.empty{border-left:3px solid #2a2e3a}
.pcfg-num{font-family:'DM Mono',monospace;font-size:.65rem;letter-spacing:.12em;text-transform:uppercase;color:#3a4050;margin-bottom:.3rem}
.pcfg-url{font-family:'DM Mono',monospace;font-size:.8rem;color:#c8c6c0;word-break:break-all;margin-bottom:.3rem}
.kw-tag{display:inline-block;font-family:'DM Mono',monospace;font-size:.68rem;padding:2px 8px;border-radius:2px;margin:2px;border:1px solid rgba(245,184,0,.25);background:rgba(245,184,0,.08);color:#f5b800}
.kw-tag.sec{border-color:rgba(148,163,184,.2);background:rgba(148,163,184,.05);color:#94a3b8}

.rcard{border:1px solid #1e2430;border-radius:4px;background:#0d1017;padding:1.8rem;margin-bottom:1.2rem}
.rcard.strong{border-left:4px solid #22c55e}
.rcard.moderate{border-left:4px solid #f5b800}
.rcard.weak{border-left:4px solid #ef4444}
.rcard-url{font-family:'DM Mono',monospace;font-size:0.78rem;color:#3a4050;margin-bottom:.4rem;word-break:break-all}
.rcard-title{font-family:'Syne',sans-serif;font-weight:700;font-size:1.05rem;color:#e8e6e0;margin-bottom:.5rem}
.metric-row{display:flex;align-items:center;gap:.8rem;padding:.35rem 0;border-bottom:1px solid #111620}
.metric-row:last-child{border-bottom:none}
.metric-name{font-family:'DM Mono',monospace;font-size:.72rem;color:#9a9890;width:100px;flex-shrink:0}
.metric-bar-wrap{flex:1;background:#111620;border-radius:2px;height:9px;overflow:hidden}
.metric-bar{height:9px;border-radius:2px}
.metric-val{font-family:'DM Mono',monospace;font-size:.72rem;font-weight:700;width:28px;text-align:right;flex-shrink:0}
.rcard-rec{font-size:0.88rem;color:#7a7870;border-top:1px solid #1a1e28;padding-top:.8rem;margin-top:.8rem;line-height:1.7}
.prompt-tag{display:inline-block;font-family:'DM Mono',monospace;font-size:.7rem;color:#9a9890;background:#111620;border:1px solid #1e2430;padding:3px 10px;border-radius:2px;margin:2px}

.detail-note-box{border:1px solid #1e2430;border-left:3px solid #f5b800;background:#0d1017;border-radius:3px;padding:1rem 1.2rem;margin:.8rem 0}
.detail-note-label{font-family:'DM Mono',monospace;font-size:.65rem;letter-spacing:.1em;text-transform:uppercase;color:#f5b800;margin-bottom:.5rem}

.ilink-card{border:1px solid #1e2430;border-radius:3px;background:#0d1017;padding:1.2rem 1.4rem;text-decoration:none;display:block;margin-bottom:.5rem}
.ilink-name{font-family:'Syne',sans-serif;font-weight:700;font-size:.9rem;color:#e8e6e0;margin-bottom:.25rem}
.ilink-desc{font-size:.82rem;color:#555c6e}
.ilink-arrow{font-family:'DM Mono',monospace;font-size:.7rem;color:#f5b800;margin-top:.4rem}
</style>
""", unsafe_allow_html=True)

# ── Import engine ─────────────────────────────────────────────────────────────
try:
    from citation_engine import (
        PageConfig, AuditConfig, ALL_LLM_MODELS, run_audit,
        make_radar_chart, make_bar_chart, make_metric_heatmap,
        make_topic_coverage_chart, make_llm_bar, make_word_index_bar,
        build_pdf, METRIC_META,
    )
    ENGINE_OK = True
except ImportError as e:
    ENGINE_OK = False; ENGINE_ERR = str(e)

def col_hex(s): return "#22c55e" if s>=70 else ("#f5b800" if s>=45 else "#ef4444")

# ── Session state ─────────────────────────────────────────────────────────────
def _init():
    for k, v in {
        "page_configs": [], "results": [], "audit_complete": False,
        "notes_md": "", "detail_notes": {},  # dict: url -> notes string
        "selected_llms": list(ALL_LLM_MODELS) if ENGINE_OK else [],
        "editing_idx": None,
    }.items():
        if k not in st.session_state:
            st.session_state[k] = v
_init()

# ═══════════════════════════════════════════════════════════════════════════════
#  HERO
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="eyebrow">Primary Client Tool  ·  AiGeoPacific</div>
<div class="hero-title">AI Citation Analyzer</div>
<p class="hero-lead">
  GEO-16 audit tool with per-page keyword scoping, Gemini-powered recommendations,
  LLM citation probability estimates, and a fully client-ready PDF report.
  Each page is scored only against its own keywords — no cross-contamination.
</p>
""", unsafe_allow_html=True)

st.markdown("""
<div class="stat-strip">
  <div class="stat-blk"><div class="stat-num">16</div><div class="stat-lbl">GEO metrics per page</div></div>
  <div class="stat-blk"><div class="stat-num">Per-page</div><div class="stat-lbl">keyword scoping</div></div>
  <div class="stat-blk"><div class="stat-num">6</div><div class="stat-lbl">LLM models assessed</div></div>
  <div class="stat-blk"><div class="stat-num">Gemini</div><div class="stat-lbl">AI enrichment (free)</div></div>
  <div class="stat-blk"><div class="stat-num">PDF</div><div class="stat-lbl">client-ready report</div></div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

if not ENGINE_OK:
    st.error(f"citation_engine.py not found: {ENGINE_ERR}")
    st.stop()

# ═══════════════════════════════════════════════════════════════════════════════
#  REPORT SETTINGS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Report Settings</div>', unsafe_allow_html=True)
rc1, rc2, rc3, rc4 = st.columns(4)
client_name = rc1.text_input("Client Name", placeholder="e.g. Acme Corp")
preparer    = rc2.text_input("Prepared by",  placeholder="Your name")
brand_name  = rc3.text_input("Brand name",   value="AiGeoPacific")
package     = rc4.selectbox("Package", ["Starter (2 URLs)", "Standard (5 URLs)", "Pro (10 URLs)"], index=1)

pkg_limits = {"Starter (2 URLs)": 2, "Standard (5 URLs)": 5, "Pro (10 URLs)": 10}
eff_limit  = pkg_limits[package]

# Gemini API key
with st.expander("  Gemini AI Enrichment — optional (free Google AI Studio key)"):
    st.markdown("""
<p style="font-size:.86rem;color:#7a7870;line-height:1.65;margin-bottom:.6rem">
  Providing a free Gemini API key (from <a href="https://aistudio.google.com" target="_blank" style="color:#f5b800">aistudio.google.com</a>)
  enables AI-powered recommendations, search prompt generation, and LLM signal analysis
  per page. A single batch call is made per page — minimal quota usage.
  Without a key, heuristic fallbacks are used (still functional, less specific).
</p>""", unsafe_allow_html=True)
    gemini_key = st.text_input("Gemini API Key", type="password",
                                placeholder="AIza...", key="gemini_key_input",
                                help="Free tier from Google AI Studio. One call per page during audit.")

# LLM selector
st.markdown('<div class="sec-label" style="margin-top:1.4rem">LLM Models to Assess</div>', unsafe_allow_html=True)
st.caption("Select which AI systems to estimate citation probability for. All estimates are heuristic — no API cost.")
llm_col1, llm_col2 = st.columns([3, 1])
with llm_col1:
    llm_cols = st.columns(3)
    selected_llms = []
    for i, model in enumerate(ALL_LLM_MODELS):
        if llm_cols[i%3].checkbox(model, value=(model in st.session_state.selected_llms), key=f"llm_{model}"):
            selected_llms.append(model)
    st.session_state.selected_llms = selected_llms
with llm_col2:
    if st.button("Select All", key="llm_all", use_container_width=True):
        st.session_state.selected_llms = list(ALL_LLM_MODELS); st.rerun()
    if st.button("Clear All",  key="llm_none", use_container_width=True):
        st.session_state.selected_llms = []; st.rerun()

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-label">Pages to Audit</div>', unsafe_allow_html=True)
st.markdown("""
<div class="sec-title">Configure each page individually</div>
<p class="body-p">
  Each URL is scored only against its own keywords.
  Use the edit panel to set primary keywords, secondary keywords, and a custom prompt per page.
</p>""", unsafe_allow_html=True)

def render_page_cards():
    cfgs = st.session_state.page_configs
    if not cfgs:
        st.markdown("""
<div style="border:1px dashed #1e2430;border-radius:4px;padding:2rem;text-align:center;color:#3a4050;margin:.5rem 0">
  <div style="font-size:1.5rem;margin-bottom:.5rem">📋</div>
  <div style="font-family:'DM Mono',monospace;font-size:.78rem;letter-spacing:.08em;text-transform:uppercase">No pages configured yet. Add your first URL below.</div>
</div>""", unsafe_allow_html=True)
        return
    for i, cfg in enumerate(cfgs):
        url    = cfg.get("url",""); pk = cfg.get("primary_kws",[]); sk = cfg.get("secondary_kws",[])
        status = "configured" if url and pk else ("partial" if url else "empty")
        pk_tags = "".join(f'<span class="kw-tag">{kw}</span>' for kw in pk[:4])
        sk_tags = "".join(f'<span class="kw-tag sec">{kw}</span>' for kw in sk[:4])
        st.markdown(f"""
<div class="pcfg-card {status}">
  <div class="pcfg-num">PAGE {i+1}</div>
  <div class="pcfg-url">{url or "(no URL set)"}</div>
  <div>{pk_tags}{sk_tags}</div>
</div>""", unsafe_allow_html=True)
        ec1, ec2, _ = st.columns([1,1,5])
        if ec1.button("Edit",   key=f"edit_{i}", use_container_width=True):
            st.session_state.editing_idx = i; st.rerun()
        if ec2.button("Remove", key=f"rem_{i}",  use_container_width=True):
            st.session_state.page_configs.pop(i)
            if st.session_state.editing_idx == i: st.session_state.editing_idx = None
            st.rerun()

render_page_cards()

editing_idx  = st.session_state.editing_idx
is_editing   = editing_idx is not None
panel_title  = f"Edit Page {editing_idx+1}" if is_editing else "Add New Page"
existing     = st.session_state.page_configs[editing_idx] if is_editing else {}

with st.expander(f"  {panel_title}", expanded=True):
    ep1, ep2 = st.columns([3,2])
    with ep1:
        new_url    = st.text_input("Page URL",     value=existing.get("url",""),    placeholder="https://example.com/your-page", key="new_url")
        new_prompt = st.text_input("Custom Search Prompt (optional)", value=existing.get("prompt",""), placeholder="e.g. What is the best technical SEO strategy for SaaS?", key="new_prompt")
    with ep2:
        new_pk_raw = st.text_area("Primary Keywords (one per line)", value="\n".join(existing.get("primary_kws",[])),  height=90, placeholder="technical SEO\non-page optimisation", key="new_pk")
        new_sk_raw = st.text_area("Secondary Keywords (one per line)", value="\n".join(existing.get("secondary_kws",[])), height=90, placeholder="crawl budget\nCore Web Vitals", key="new_sk")
    new_type = st.selectbox("Content Type", ["blog","landing","product","news","faq"],
                            index=["blog","landing","product","news","faq"].index(existing.get("content_type","blog")), key="new_type")

    b1, b2, _ = st.columns([1,1,4])
    if b1.button("Save" if is_editing else "Add Page", type="primary", use_container_width=True):
        if not new_url.strip().startswith("http"):
            st.warning("URL must start with http:// or https://")
        else:
            entry = {
                "url": new_url.strip(),
                "primary_kws":   [k.strip() for k in new_pk_raw.splitlines() if k.strip()][:6],
                "secondary_kws": [k.strip() for k in new_sk_raw.splitlines() if k.strip()][:8],
                "prompt": new_prompt.strip(), "content_type": new_type,
            }
            if is_editing: st.session_state.page_configs[editing_idx] = entry
            elif len(st.session_state.page_configs) >= eff_limit: st.warning(f"Package limit: {eff_limit} URLs.")
            else: st.session_state.page_configs.append(entry)
            st.session_state.editing_idx = None; st.rerun()
    if b2.button("Cancel", use_container_width=True):
        st.session_state.editing_idx = None; st.rerun()

n_cfg = len(st.session_state.page_configs)
if n_cfg > 0: st.caption(f"{n_cfg} / {eff_limit} pages configured")

rc_col, _ = st.columns([1,3])
with rc_col:
    run_btn = st.button("Run Citation Audit", type="primary", use_container_width=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  RUN AUDIT
# ═══════════════════════════════════════════════════════════════════════════════
if run_btn:
    cfgs = st.session_state.page_configs
    gkey = st.session_state.get("gemini_key_input","").strip()

    if not cfgs: st.warning("Add at least one page.")
    elif not st.session_state.selected_llms: st.warning("Select at least one LLM.")
    elif any(not c.get("primary_kws") for c in cfgs): st.warning("Each page needs at least one primary keyword.")
    else:
        page_cfgs = [PageConfig(
            url=c["url"], primary_keywords=c.get("primary_kws",[]),
            secondary_keywords=c.get("secondary_kws",[]),
            custom_prompt=c.get("prompt",""), content_type=c.get("content_type","blog"),
        ) for c in cfgs]

        audit_cfg = AuditConfig(
            pages=page_cfgs, selected_llms=st.session_state.selected_llms,
            client_name=client_name, preparer=preparer,
            brand_name=brand_name, package=package, gemini_api_key=gkey,
        )
        st.session_state.results = []; st.session_state.audit_complete = False

        prog = st.progress(0, text="Starting audit...")
        status = st.empty()
        if gkey:
            status.markdown('<div style="font-family:DM Mono,monospace;font-size:.78rem;color:#22c55e">Gemini AI enrichment enabled — AI-powered recommendations will be generated per page.</div>', unsafe_allow_html=True)

        def on_progress(i, total, url):
            prog.progress(i/total, text=f"Analyzing {i+1}/{total}: {url[:55]}...")
            status.markdown(f'<div style="font-family:DM Mono,monospace;font-size:.78rem;color:#555c6e">{"Fetching + AI enrichment" if gkey else "Fetching"}: {url[:65]}...</div>', unsafe_allow_html=True)

        try:
            results = run_audit(audit_cfg, progress_cb=on_progress)
            st.session_state.results = results; st.session_state.audit_complete = True
            avg = int(sum(r.cqs for r in results)/len(results))
            n_s = sum(1 for r in results if r.cqs>=70); n_w = sum(1 for r in results if r.cqs<45)
            st.session_state.notes_md = (
                f"# Audit Report: {client_name or 'Client'}\n\n"
                f"**Audit Date:** {datetime.datetime.now().strftime('%B %d, %Y')}\n"
                f"**LLMs Assessed:** {', '.join(st.session_state.selected_llms)}\n\n"
                f"## Executive Summary\n\n"
                f"This audit covers {len(results)} page(s) scored across 16 GEO-16 metrics, "
                f"each against its own keyword configuration.\n\n"
                f"## Key Findings\n\n"
                f"- Average CQS: **{avg} / 100**\n"
                f"- Strong pages (70 and above): **{n_s}** of {len(results)}\n"
                f"- Pages needing attention: **{n_w}** of {len(results)}\n\n"
                f"## Priority Actions\n\n1. \n2. \n3. \n\n"
            )
        except Exception as e:
            st.error(f"Audit failed: {e}")
        finally:
            prog.empty(); status.empty()

        if st.session_state.audit_complete:
            st.success(f"Audit complete. {len(cfgs)} page(s) analyzed across 16 metrics.{' Gemini AI enrichment applied.' if gkey else ''}")

# ═══════════════════════════════════════════════════════════════════════════════
#  RESULTS
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.audit_complete and st.session_state.results:
    results  = st.session_state.results
    sorted_r = sorted(results, key=lambda x: x.cqs)
    avg_cqs  = int(sum(r.cqs for r in results)/len(results))
    n_strong = sum(1 for r in results if r.cqs>=70)
    n_weak   = sum(1 for r in results if r.cqs<45)
    avg_wc   = int(sum(r.word_count for r in results)/len(results))

    st.markdown('<div class="sec-label">Audit Summary</div>', unsafe_allow_html=True)
    m1,m2,m3,m4,m5 = st.columns(5)
    m1.metric("Avg CQS",       f"{avg_cqs} / 100")
    m2.metric("Strong Pages",  f"{n_strong} / {len(results)}")
    m3.metric("Need Attention",f"{n_weak} / {len(results)}")
    m4.metric("Avg Word Count",f"{avg_wc:,}")
    m5.metric("LLMs Assessed", str(len(st.session_state.selected_llms)))

    # CQS bar chart (dark — fine for screen)
    st.markdown('<div class="sec-label" style="margin-top:1.5rem">CQS Overview</div>', unsafe_allow_html=True)
    fig_bar = make_bar_chart(results, for_pdf=False)
    st.pyplot(fig_bar, use_container_width=True); plt.close(fig_bar)

    # LLM overview table
    if st.session_state.selected_llms:
        st.markdown('<div class="sec-label" style="margin-top:1.5rem">LLM Citation Probability Overview</div>', unsafe_allow_html=True)
        st.caption("Heuristic estimates per model. Gemini-enriched signals shown when API key was provided.")
        llm_rows = []
        for r in results:
            row = {"Page": r.title[:35]}
            for est in r.llm_estimates: row[est.model[:18]] = f"{est.probability}%"
            llm_rows.append(row)
        if llm_rows: st.dataframe(pd.DataFrame(llm_rows), use_container_width=True)

    # Topic coverage matrix
    st.markdown('<div class="sec-label" style="margin-top:1.5rem">Topic Coverage Matrix</div>', unsafe_allow_html=True)
    st.caption("Each page scored against its own keywords only.")
    fig_tc = make_topic_coverage_chart(results, for_pdf=False)
    if fig_tc: st.pyplot(fig_tc, use_container_width=True); plt.close(fig_tc)

    # 16-metric heatmap
    st.markdown('<div class="sec-label" style="margin-top:1.5rem">16-Metric Heatmap</div>', unsafe_allow_html=True)
    fig_heat = make_metric_heatmap(results, for_pdf=False)
    st.pyplot(fig_heat, use_container_width=True); plt.close(fig_heat)

    # Score breakdown — full names, vertical layout
    st.markdown('<div class="sec-label" style="margin-top:1.5rem">Score Breakdown — Full Metric Names</div>', unsafe_allow_html=True)
    trows = []
    for r in sorted_r:
        s = r.scores
        trows.append({
            "Page": r.title[:35], "CQS": r.cqs,
            "Citation Density": s.citation_density, "Link Ratio": s.link_ratio,
            "Source Diversity": s.source_diversity, "Authority": s.authority,
            "Topical Relevance": s.topical_relevance, "Unsupported Claims": s.unsupported_claims,
            "Citation Placement": s.placement, "GEO Readiness": s.geo_readiness,
            "Structure": s.structure, "Content Freshness": s.freshness,
            "Schema Signals": s.schema_signals, "BLUF Score": s.bluf_score,
            "Earned Media": s.earned_media, "Content Depth": s.content_depth,
            "Readability": s.readability, "Meta Freshness": s.meta_freshness,
        })
    st.dataframe(pd.DataFrame(trows), use_container_width=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    # ── Per-page cards ────────────────────────────────────────────────────────
    st.markdown('<div class="sec-label">Page-by-Page Findings</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Detailed Analysis — Priority Order</div>', unsafe_allow_html=True)
    st.caption("Pages needing most work shown first. Expand each card for radar chart, LLM bar, and word index.")

    for r in sorted_r:
        s = r.scores
        metric_items = [
            ("Citation Density", s.citation_density), ("Link Ratio", s.link_ratio),
            ("Diversity", s.source_diversity), ("Authority", s.authority),
            ("Topical", s.topical_relevance), ("Unsupported", s.unsupported_claims),
            ("Placement", s.placement), ("GEO", s.geo_readiness),
            ("Structure", s.structure), ("Freshness", s.freshness),
            ("Schema", s.schema_signals), ("BLUF", s.bluf_score),
            ("Earned", s.earned_media), ("Depth", s.content_depth),
            ("Readability", s.readability), ("Meta Fresh", s.meta_freshness),
        ]
        bars_html = "".join(f"""
<div class="metric-row">
  <div class="metric-name">{name}</div>
  <div class="metric-bar-wrap"><div class="metric-bar" style="width:{v}%;background:{col_hex(v)}"></div></div>
  <div class="metric-val" style="color:{col_hex(v)}">{v}</div>
</div>""" for name, v in metric_items)

        pk_tags = "".join(f'<span class="kw-tag">{kw}</span>' for kw in r.page_cfg.primary_keywords[:4])
        sk_tags = "".join(f'<span class="kw-tag sec">{kw}</span>' for kw in r.page_cfg.secondary_keywords[:4])
        kw_ctx  = f'<div style="margin-bottom:.5rem">{pk_tags}{sk_tags}</div>'
        if r.page_cfg.custom_prompt:
            kw_ctx += f'<div style="font-family:DM Mono,monospace;font-size:.7rem;color:#555c6e;margin-bottom:.5rem;font-style:italic">Prompt: {r.page_cfg.custom_prompt[:80]}</div>'

        llm_chips = "".join(f"""<span style="font-family:'DM Mono',monospace;font-size:.7rem;padding:3px 10px;border-radius:2px;margin:2px;
border:1px solid {'rgba(34,197,94,.3)' if e.probability>=70 else ('rgba(245,184,0,.3)' if e.probability>=45 else 'rgba(239,68,68,.3)')};
background:{'rgba(34,197,94,.07)' if e.probability>=70 else ('rgba(245,184,0,.07)' if e.probability>=45 else 'rgba(239,68,68,.07)')};
color:{'#22c55e' if e.probability>=70 else ('#f5b800' if e.probability>=45 else '#ef4444')}">{e.model[:14]}: {e.probability}%</span>""" for e in r.llm_estimates)

        recs_html = "".join(
            f'<div class="rec-item" style="padding:.3rem 0"><strong style="color:#c8c6c0;font-size:.84rem">{i}.</strong> <span style="font-size:.88rem;color:#7a7870">{rec}</span></div>'
            for i, rec in enumerate(r.recommendations, 1)
        )

        prompts_html = ""
        if r.auto_prompts:
            prompts_html = '<div style="margin-top:.8rem"><div style="font-family:DM Mono,monospace;font-size:.65rem;color:#3a4050;text-transform:uppercase;letter-spacing:.1em;margin-bottom:.4rem">Suggested Search Prompts</div>'
            prompts_html += "".join(f'<span class="prompt-tag">{p}</span>' for p in r.auto_prompts[:5])
            prompts_html += "</div>"

        ai_badge = '<span style="font-family:DM Mono,monospace;font-size:.65rem;color:#22c55e;background:rgba(34,197,94,.08);border:1px solid rgba(34,197,94,.2);padding:2px 8px;border-radius:2px;margin-left:.6rem">AI-enriched</span>' if st.session_state.get("gemini_key_input","").strip() else ""

        st.markdown(f"""
<div class="rcard {r.tier}">
  <div class="rcard-url">{r.url}</div>
  <div class="rcard-title">{r.tier_emoji} {r.title} <span style="font-family:'DM Mono',monospace;font-size:.8rem;color:{col_hex(r.cqs)};font-weight:700">CQS {r.cqs} / 100</span>{ai_badge}</div>
  <div style="margin-bottom:.8rem">{kw_ctx}</div>
  <div style="font-family:'DM Mono',monospace;font-size:.65rem;color:#3a4050;text-transform:uppercase;letter-spacing:.1em;margin-bottom:.4rem">LLM Citation Probability</div>
  <div style="margin-bottom:.9rem;line-height:2">{llm_chips}</div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.2rem">
    <div>
      <div style="font-family:'DM Mono',monospace;font-size:.65rem;letter-spacing:.1em;text-transform:uppercase;color:#3a4050;margin-bottom:.4rem">16 Metric Scores</div>
      {bars_html}
    </div>
    <div>
      <div style="font-family:'DM Mono',monospace;font-size:.65rem;letter-spacing:.1em;text-transform:uppercase;color:#3a4050;margin-bottom:.4rem">Stats</div>
      <div style="font-size:.86rem;color:#7a7870;line-height:2">
        Words: <strong style="color:#c8c6c0">{r.word_count:,}</strong> &nbsp; Links: <strong style="color:#c8c6c0">{r.link_ratio_label}</strong><br>
        Citations: <strong style="color:#c8c6c0">{r.n_cite_patterns}</strong> &nbsp; Unsupported: <strong style="color:{'#ef4444' if r.unsupported_count>0 else '#22c55e'}">{r.unsupported_count}</strong>
      </div>
      {prompts_html}
    </div>
  </div>
  <div class="rcard-rec">{recs_html}</div>
</div>""", unsafe_allow_html=True)

        # Expandable extras
        with st.expander(f"  Charts: Radar, LLM Bar, Word Index — {r.title[:40]}"):
            ch1, ch2 = st.columns([1,1])
            with ch1:
                st.caption("16-metric radar")
                fig_r = make_radar_chart(r, for_pdf=False)
                st.pyplot(fig_r, use_container_width=True); plt.close(fig_r)
            with ch2:
                if r.llm_estimates:
                    st.caption("LLM citation probability")
                    fig_l = make_llm_bar(r, for_pdf=False)
                    if fig_l: st.pyplot(fig_l, use_container_width=True); plt.close(fig_l)
            if r.word_index:
                st.caption("Word Index — Top 20 content words (gold = primary keyword, blue = secondary)")
                fig_wi = make_word_index_bar(r, for_pdf=False)
                if fig_wi: st.pyplot(fig_wi, use_container_width=True); plt.close(fig_wi)

        # LLM signal detail
        if r.llm_estimates:
            with st.expander(f"  LLM Signal Detail — {r.title[:40]}"):
                for est in r.llm_estimates:
                    pc = col_hex(est.probability)
                    st.markdown(f"""
<div style="border:1px solid #1e2430;border-radius:3px;background:#0d1017;padding:1rem 1.2rem;margin-bottom:.5rem">
  <div style="display:flex;justify-content:space-between;margin-bottom:.3rem">
    <span style="font-family:'Syne',sans-serif;font-weight:700;font-size:.95rem;color:#e8e6e0">{est.model}</span>
    <span style="font-family:'DM Mono',monospace;font-weight:700;color:{pc};font-size:1.1rem">{est.probability}%</span>
  </div>
  <div style="font-size:.86rem;color:#9a9890;line-height:1.65">{est.signal}</div>
</div>""", unsafe_allow_html=True)

    # ═══════════════════════════════════════════════════════════════════════════
    #  DETAIL NOTES — per-page auditor analysis (FIX 4)
    # ═══════════════════════════════════════════════════════════════════════════
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown('<div class="sec-label">Auditor Notes</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Detail Findings — per page</div>', unsafe_allow_html=True)
    st.markdown("""
<p class="body-p">
  Write your page-specific analysis here. This section appears in the
  <strong style="color:#e8e6e0">Detailed Page Findings</strong> section of the PDF report,
  directly above the radar chart for each page.
  Supports Markdown:
  <code style="color:#f5b800;background:rgba(245,184,0,.08);padding:2px 5px;border-radius:2px">## Heading</code>
  <code style="color:#f5b800;background:rgba(245,184,0,.08);padding:2px 5px;border-radius:2px">**bold**</code>
  <code style="color:#f5b800;background:rgba(245,184,0,.08);padding:2px 5px;border-radius:2px">- list</code>
  <code style="color:#f5b800;background:rgba(245,184,0,.08);padding:2px 5px;border-radius:2px">1. numbered</code>
</p>""", unsafe_allow_html=True)

    for r in results:
        existing_note = st.session_state.detail_notes.get(r.url, "")
        with st.expander(f"  Detail Notes: {r.title[:55]}  [{r.tier_emoji} CQS {r.cqs}]"):
            note = st.text_area(
                f"Analysis for {r.title[:40]}",
                value=existing_note,
                height=180,
                placeholder=f"Write your auditor analysis for this page.\n\nExample:\n## Key Issues\n- Citations are concentrated in the conclusion only\n- 21 unsupported claims detected\n\n## Priority Fix\nAdd FAQ schema and move core answer to paragraph 1.",
                key=f"detail_{r.url}",
                label_visibility="collapsed",
            )
            st.session_state.detail_notes[r.url] = note
            if note.strip():
                with st.expander("Preview"):
                    st.markdown(note)

    # ═══════════════════════════════════════════════════════════════════════════
    #  EXECUTIVE SUMMARY EDITOR
    # ═══════════════════════════════════════════════════════════════════════════
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown('<div class="sec-label">Executive Summary</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Report-level summary editor</div>', unsafe_allow_html=True)
    notes_md = st.text_area(
        "Executive Summary (Markdown)",
        value=st.session_state.notes_md,
        height=300,
        label_visibility="collapsed",
    )
    st.session_state.notes_md = notes_md
    with st.expander("  Preview executive summary"):
        st.markdown(notes_md)

    # ═══════════════════════════════════════════════════════════════════════════
    #  PDF REPORT
    # ═══════════════════════════════════════════════════════════════════════════
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown('<div class="sec-label">Generate Report</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Download Client-Ready PDF</div>', unsafe_allow_html=True)

    po1, po2 = st.columns([2,1])
    with po2:
        inc_recs     = st.checkbox("Include recommendations",     value=True)
        inc_table    = st.checkbox("Include score tables",         value=True)
        inc_appendix = st.checkbox("Include methodology appendix", value=True)

    gc, _ = st.columns([1,3])
    with gc:
        gen_btn = st.button("Download PDF Report", type="primary", use_container_width=True)

    if gen_btn:
        report_cfg = AuditConfig(
            pages=[PageConfig(
                url=c["url"], primary_keywords=c.get("primary_kws",[]),
                secondary_keywords=c.get("secondary_kws",[]),
                custom_prompt=c.get("prompt",""), content_type=c.get("content_type","blog"),
            ) for c in st.session_state.page_configs],
            selected_llms=st.session_state.selected_llms,
            client_name=client_name, preparer=preparer,
            brand_name=brand_name, package=package,
            inc_recs=inc_recs, inc_table=inc_table, inc_appendix=inc_appendix,
        )
        try:
            with st.spinner("Building PDF report..."):
                pdf_bytes = build_pdf(
                    results, report_cfg, notes_md,
                    detail_notes_map=st.session_state.detail_notes,
                )
            fname = f"AiCitationReport_{(client_name or 'Client').replace(' ','_')}_{datetime.datetime.now().strftime('%Y%m%d')}.pdf"
            st.download_button("Download PDF Report", data=pdf_bytes,
                               file_name=fname, mime="application/pdf",
                               type="primary", use_container_width=True)
            st.success(f"Report ready: {fname}")
        except Exception as e:
            st.error(f"PDF generation failed: {e}")

    # ── Appendix on-screen ────────────────────────────────────────────────────
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown('<div class="sec-label">Appendix</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-title">Methodology and Metric Reference</div>', unsafe_allow_html=True)

    with st.expander("  A. CQS Formula and Weights"):
        st.markdown("""
**The Citation Quality Score is a weighted composite:**

CQS = Citation Density (9%) + Source Diversity (7%) + Authority (13%) + Topical Relevance (12%)
     + Unsupported Claims (9%) + GEO Readiness (9%) + BLUF Score (7%) + Content Depth (7%)
     + Link Ratio (4%) + Placement (6%) + Structure (6%) + Schema Signals (6%)
     + Earned Media (5%) + Freshness (4%) + Readability (4%) + Meta Freshness (2%)

Pages scoring **70 or above** achieve a 78% cross-engine citation rate per the GEO-16 study.
""")

    with st.expander("  B. LLM Citation Simulation Model"):
        st.markdown("""
Citation probability estimates are **heuristic models** — no external API calls.
Each model is calculated by weighting the 16 GEO metrics according to published research:

| LLM | Primary Signals |
|---|---|
| Google AI Overview | Schema (22%), Freshness (18%), Structure (15%), BLUF (15%) |
| ChatGPT (GPT-4o) | Authority (25%), Earned Media (20%), Citation Density (20%) |
| Perplexity AI | BLUF (25%), Citation Density (22%), Placement (20%) |
| Google Gemini | Structure (20%), Schema (18%), Readability (18%) |
| Microsoft Copilot | Citation Density (20%), Authority (22%), Schema (20%) |
| Claude (Anthropic) | Readability (22%), Unsupported Claims (22%), Depth (20%) |

When a Gemini API key is provided, signal explanations are generated by Gemini and are page-specific.
""")

    with st.expander("  C. Word Index Methodology"):
        st.markdown("""
The Word Index counts significant content words (3+ characters, stop words excluded).
Words are classified by relevance: **Primary** (in primary keywords), **Secondary** (in secondary keywords), **General** (other content).
High Primary word frequency signals strong topical alignment with your defined intent.
""")

    st.markdown('<div class="sec-label" style="margin-top:1.2rem">D. Individual Metric Definitions</div>', unsafe_allow_html=True)
    a1, a2 = st.columns(2)
    for i, m in enumerate(METRIC_META):
        col = a1 if i%2==0 else a2
        with col:
            with st.expander(f"  {m['name']}  |  {m['weight']}"):
                st.markdown(f"**Measures:** {m['measures']}\n\n**Why it matters:** {m['why']}\n\n**Score guide:** {m['ranges']}")

elif not st.session_state.audit_complete:
    st.markdown("""
<div style="border:1px dashed #1e2430;border-radius:4px;padding:3rem 2rem;text-align:center;color:#3a3e4a">
  <div style="font-size:2rem;margin-bottom:.7rem">🔗</div>
  <div style="font-family:'DM Mono',monospace;font-size:.8rem;letter-spacing:.1em;text-transform:uppercase;line-height:1.9">
    Add pages, configure keywords, select LLMs, then click Run Citation Audit.<br>
    <span style="font-size:.7rem;color:#2a2e3a">Per-page scoping  ·  16 GEO metrics  ·  Gemini AI enrichment  ·  LLM estimates  ·  PDF report</span>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)
lnk1, lnk2, lnk3 = st.columns(3)
for col, name, desc, href, arrow in [
    (lnk1, "Semantic Density Analyzer", "BERT sentence-level density with URL fetch and file upload.", "/3_Semantic_Density", "Analyze content density"),
    (lnk2, "Semantic SEO Analyzer",     "Compare article against target keyword with Gemini rewrites.", "/", "Open core analyzer"),
    (lnk3, "AiGeoPacific Home",         "All tools, service packages, and Fiverr gig overview.", "/0_Home", "See all tools"),
]:
    col.markdown(f'<a class="ilink-card" href="{href}" target="_self"><div class="ilink-name">{name}</div><div class="ilink-desc">{desc}</div><div class="ilink-arrow">{arrow}</div></a>', unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("""
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.5rem;padding:.5rem 0 1rem">
  <span style="font-family:'Syne',sans-serif;font-weight:800;color:#f5b800;font-size:.95rem">AiGeoPacific</span>
  <span style="font-family:'DM Mono',monospace;font-size:.65rem;color:#2a2e3a;letter-spacing:.06em">AI Citation Analyzer v3  ·  aigeopacific.streamlit.app</span>
</div>
""", unsafe_allow_html=True)