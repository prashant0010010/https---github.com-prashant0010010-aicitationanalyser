"""
2_AI_Citation_Analyzer.py — AiGeoPacific Citation Analyzer UI.
All business logic lives in modules/. This file is UI only.
"""

import io
import streamlit as st

from modules.models import (
    PageConfig, AuditConfig, LLM_NAMES,
    METRIC_WEIGHTS, METRIC_SHORT_NAMES,
    SCORE_GREEN, SCORE_AMBER, SCORE_RED, GOLD
)
from modules.audit_runner import run_audit
from modules.pdf_builder import build_pdf

# ──────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="AI Citation Analyzer | AiGeoPacific",
    page_icon="🔗",
    layout="wide",
)

# ──────────────────────────────────────────────────────────────────────────────
# DARK THEME CSS
# ──────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600&family=Syne:wght@700;800&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    background-color: #0a0c10;
    color: #e5e7eb;
    font-family: 'DM Sans', sans-serif;
}
h1, h2, h3 { font-family: 'Syne', sans-serif; color: #f5b800; }
.stButton>button {
    background: #f5b800; color: #0a0c10; font-weight: 700;
    border: none; border-radius: 6px; padding: 0.5rem 1.2rem;
}
.stButton>button:hover { background: #d4a000; }
.metric-card {
    background: #141720; border-radius: 10px; padding: 1rem;
    border: 1px solid #374151; margin-bottom: 0.5rem;
}
.score-green { color: #4ade80; font-weight: 700; }
.score-amber { color: #fbbf24; font-weight: 700; }
.score-red   { color: #f87171; font-weight: 700; }
.tag-chip {
    display: inline-block; padding: 2px 8px; border-radius: 4px;
    font-size: 11px; font-weight: 600; margin: 2px;
}
.chip-green { background: #166534; color: #dcfce7; }
.chip-amber { background: #92400e; color: #fef3c7; }
.chip-red   { background: #991b1b; color: #fee2e2; }
.section-label {
    font-family: 'DM Mono', monospace; font-size: 11px;
    color: #6b7280; text-transform: uppercase; letter-spacing: 2px;
    margin-bottom: 4px;
}
.win-item {
    background: #141720; border-left: 3px solid #f5b800;
    padding: 8px 12px; margin: 4px 0; border-radius: 0 6px 6px 0;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# SESSION STATE INIT
# ──────────────────────────────────────────────────────────────────────────────

def _init_state():
    defaults = {
        "page_configs": [],
        "audit_result": None,
        "edit_idx": None,
        "executive_notes": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _score_chip(score: float) -> str:
    if score >= 70:
        return f'<span class="tag-chip chip-green">{score:.0f} Strong</span>'
    if score >= 45:
        return f'<span class="tag-chip chip-amber">{score:.0f} Fair</span>'
    return f'<span class="tag-chip chip-red">{score:.0f} Weak</span>'


def _score_color(score: float) -> str:
    if score >= 70: return "score-green"
    if score >= 45: return "score-amber"
    return "score-red"


def _progress_bar_html(score: float, label: str = "") -> str:
    if score >= 70:
        color = "#4ade80"
    elif score >= 45:
        color = "#fbbf24"
    else:
        color = "#f87171"
    pct = max(1, score)
    return f"""
    <div style="margin:4px 0;">
      <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:2px;">
        <span>{label}</span>
        <span style="color:{color};font-weight:700;">{score:.0f}</span>
      </div>
      <div style="background:#374151;border-radius:4px;height:8px;">
        <div style="background:{color};width:{pct}%;border-radius:4px;height:8px;"></div>
      </div>
    </div>
    """


# ──────────────────────────────────────────────────────────────────────────────
# PAGE CONFIGURATION PANEL
# ──────────────────────────────────────────────────────────────────────────────

def _render_page_config_panel():
    st.markdown("### Pages to Audit")

    # Existing page cards
    for i, cfg in enumerate(st.session_state.page_configs):
        with st.container():
            col_info, col_edit, col_del = st.columns([7, 1, 1])
            with col_info:
                st.markdown(
                    f'<div class="metric-card"><b style="color:#f5b800">{cfg.url}</b><br>'
                    f'<span class="section-label">Primary: </span>{", ".join(cfg.primary_keywords[:3])}'
                    f' &nbsp;|&nbsp; <span class="section-label">Type: </span>{cfg.content_type}</div>',
                    unsafe_allow_html=True
                )
            with col_edit:
                if st.button("Edit", key=f"edit_{i}"):
                    st.session_state.edit_idx = i
                    st.rerun()
            with col_del:
                if st.button("Del", key=f"del_{i}"):
                    st.session_state.page_configs.pop(i)
                    if st.session_state.edit_idx == i:
                        st.session_state.edit_idx = None
                    st.rerun()

    # Add/Edit expander
    edit_idx = st.session_state.edit_idx
    is_edit  = edit_idx is not None
    existing = st.session_state.page_configs[edit_idx] if is_edit else None

    with st.expander("Add / Edit Page", expanded=(len(st.session_state.page_configs) == 0 or is_edit)):
        url = st.text_input(
            "Page URL",
            value=existing.url if existing else "https://",
            key="cfg_url"
        )
        pk_raw = st.text_input(
            "Primary Keywords (comma-separated)",
            value=", ".join(existing.primary_keywords) if existing else "",
            key="cfg_pk"
        )
        sk_raw = st.text_input(
            "Secondary Keywords (comma-separated)",
            value=", ".join(existing.secondary_keywords) if existing else "",
            key="cfg_sk"
        )
        content_type = st.selectbox(
            "Content Type",
            ["blog", "product", "landing", "docs", "news"],
            index=["blog", "product", "landing", "docs", "news"].index(existing.content_type) if existing else 0,
            key="cfg_type"
        )
        custom_prompt = st.text_area(
            "Custom Audit Notes (optional)",
            value=existing.custom_prompt if existing else "",
            key="cfg_prompt", height=70
        )

        col_save, col_cancel = st.columns(2)
        with col_save:
            if st.button("Save Page", use_container_width=True):
                cfg = PageConfig(
                    url=url.strip(),
                    primary_keywords=[k.strip() for k in pk_raw.split(",") if k.strip()],
                    secondary_keywords=[k.strip() for k in sk_raw.split(",") if k.strip()],
                    content_type=content_type,
                    custom_prompt=custom_prompt.strip(),
                )
                if is_edit:
                    # Preserve auditor notes if already set
                    cfg.auditor_notes = existing.auditor_notes
                    st.session_state.page_configs[edit_idx] = cfg
                    st.session_state.edit_idx = None
                else:
                    st.session_state.page_configs.append(cfg)
                st.rerun()
        with col_cancel:
            if is_edit and st.button("Cancel", use_container_width=True):
                st.session_state.edit_idx = None
                st.rerun()


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT SETTINGS PANEL
# ──────────────────────────────────────────────────────────────────────────────

def _render_audit_settings() -> AuditConfig:
    st.markdown("### Report Settings")

    report_title = st.text_input("Report Title", value="AI Citation Analysis Report")
    client_name  = st.text_input("Client Name (optional)", value="")

    st.markdown("**Select LLM Models**")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Select All"):
            st.session_state["llm_sel"] = {m: True for m in LLM_NAMES}
    with col2:
        if st.button("Clear All"):
            st.session_state["llm_sel"] = {m: False for m in LLM_NAMES}

    if "llm_sel" not in st.session_state:
        st.session_state["llm_sel"] = {m: True for m in LLM_NAMES}

    selected_llms = []
    cols = st.columns(3)
    for i, llm in enumerate(LLM_NAMES):
        with cols[i % 3]:
            checked = st.checkbox(llm, value=st.session_state["llm_sel"].get(llm, True), key=f"llm_{llm}")
            if checked:
                selected_llms.append(llm)

    gemini_key = st.text_input(
        "Gemini API Key (optional, for AI enrichment)",
        value="",
        type="password",
        help="Free key from Google AI Studio. If blank, heuristic enrichment is used — zero API cost."
    )

    exec_notes = st.text_area(
        "Executive Summary Notes (Markdown)",
        value=st.session_state.executive_notes,
        height=100,
        key="exec_notes_input"
    )
    st.session_state.executive_notes = exec_notes

    # Build page configs with current auditor notes
    pages = []
    for cfg in st.session_state.page_configs:
        pages.append(cfg)  # auditor_notes updated below in results section

    return AuditConfig(
        pages=pages,
        selected_llms=selected_llms or LLM_NAMES,
        gemini_api_key=gemini_key,
        report_title=report_title,
        client_name=client_name,
        executive_summary_notes=exec_notes,
    )


# ──────────────────────────────────────────────────────────────────────────────
# RESULTS RENDERING
# ──────────────────────────────────────────────────────────────────────────────

def _render_results():
    result = st.session_state.audit_result
    if not result:
        return

    st.markdown("---")
    st.markdown("## Audit Results")

    # Summary bar
    avg = result.avg_cqs
    n   = len(result.pages)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pages Audited",   n)
    c2.metric("Average CQS",     avg)
    c3.metric("Strong (70+)",    len(result.strong_pages))
    c4.metric("Needs Work",      len(result.weak_pages))

    # Overall enrichment preview
    if result.overall_enrichment.business_impact:
        st.markdown("### Overall Business Impact")
        st.info(result.overall_enrichment.business_impact)

    if result.overall_enrichment.quick_wins:
        st.markdown("### Overall Quick Wins")
        for i, win in enumerate(result.overall_enrichment.quick_wins[:5], 1):
            st.markdown(f'<div class="win-item">{i}. {win}</div>', unsafe_allow_html=True)

    st.markdown("---")

    # CQS bar chart
    from modules.charts import make_cqs_bar_chart, make_metric_heatmap
    st.markdown("### CQS Overview")
    cqs_buf = make_cqs_bar_chart(result)
    st.image(cqs_buf, use_container_width=True)

    # Heatmap
    with st.expander("Score Heatmap — All Pages x All Metrics"):
        hm_buf = make_metric_heatmap(result)
        st.image(hm_buf, use_container_width=True)

    # Score breakdown dataframe
    with st.expander("Score Breakdown Table"):
        import pandas as pd
        metrics = list(METRIC_WEIGHTS.keys())
        data = {
            "Metric":  metrics,
            "Weight":  [f"{v*100:.0f}%" for v in METRIC_WEIGHTS.values()],
        }
        for p in result.pages:
            data[p.title[:20]] = [f"{p.scores.as_dict[m]:.0f}" for m in metrics]
        data["Avg"] = [f"{sum(p.scores.as_dict[m] for p in result.pages)/n:.0f}" for m in metrics]
        st.dataframe(pd.DataFrame(data), use_container_width=True)

    # Per-page result cards
    st.markdown("---")
    st.markdown("### Per-Page Results")

    from modules.charts import make_radar_chart, make_llm_bar, make_word_index_bar

    for page in result.pages:
        cqs = page.scores.cqs
        with st.expander(f"{page.title}  |  CQS: {cqs}", expanded=(len(result.pages) == 1)):
            if page.fetch_error:
                st.error(f"Fetch error: {page.fetch_error}")

            # Score chips row
            chip_html = " ".join(
                f'<span class="tag-chip {"chip-green" if v>=70 else "chip-amber" if v>=45 else "chip-red"}">'
                f'{METRIC_SHORT_NAMES.get(m, m)}: {v:.0f}</span>'
                for m, v in page.scores.as_dict.items()
            )
            st.markdown(chip_html, unsafe_allow_html=True)
            st.markdown("")

            # Charts
            col_radar, col_llm = st.columns(2)
            with col_radar:
                st.image(make_radar_chart(page), use_container_width=True)
            with col_llm:
                st.image(make_llm_bar(page), use_container_width=True)

            # Progress bars (all 16)
            st.markdown("**All 16 Metric Scores**")
            bars_html = "".join(
                _progress_bar_html(v, m)
                for m, v in page.scores.as_dict.items()
            )
            st.markdown(bars_html, unsafe_allow_html=True)

            # Enrichment
            e = page.enrichment
            if e.business_impact:
                st.markdown("**Business Impact**")
                st.info(e.business_impact)

            if e.quick_wins:
                st.markdown("**Quick Wins**")
                for i, win in enumerate(e.quick_wins[:5], 1):
                    st.markdown(f'<div class="win-item">{i}. {win}</div>', unsafe_allow_html=True)

            if e.recommendations:
                st.markdown("**Priority Recommendations**")
                for rec in e.recommendations:
                    pri    = rec.get("priority", "")
                    action = rec.get("action", "")
                    st.markdown(f"**{pri}** {action}")

            if e.ideal_targets:
                with st.expander("Ideal Targets and Benchmarks"):
                    for k, v in e.ideal_targets.items():
                        st.markdown(f"- **{k.replace('_',' ').title()}**: {v}")

            if e.llm_key_signals:
                with st.expander("LLM Citation Interpretation"):
                    for model, interp in e.llm_key_signals.items():
                        prob = next((x.probability for x in page.llm_estimates if x.model == model), 0)
                        cls  = "score-green" if prob >= 70 else "score-amber" if prob >= 45 else "score-red"
                        st.markdown(f'<span class="{cls}"><b>{model}</b> ({prob}%)</span>  {interp}', unsafe_allow_html=True)

            if e.suggested_search_prompts:
                with st.expander("Suggested Search Prompts"):
                    for i, p in enumerate(e.suggested_search_prompts[:6], 1):
                        st.markdown(f"{i}. _{p}_")

            if page.word_index:
                with st.expander("Word Index Chart"):
                    st.image(make_word_index_bar(page), use_container_width=True)

            # Auditor notes editor
            st.markdown("**Auditor Analysis** (included in PDF)")
            notes = st.text_area(
                "Your analysis notes (Markdown)",
                value=page.config.auditor_notes,
                height=100,
                key=f"notes_{page.config.url}"
            )
            page.config.auditor_notes = notes

    # PDF download
    st.markdown("---")
    st.markdown("### Download Report")
    col_pdf, col_info = st.columns([2, 3])
    with col_pdf:
        if st.button("Generate PDF Report", use_container_width=True):
            # Sync executive notes
            result.config.executive_summary_notes = st.session_state.executive_notes
            with st.spinner("Building PDF..."):
                pdf_buf = build_pdf(result)
            st.download_button(
                label="Download PDF",
                data=pdf_buf,
                file_name=f"aigeopacific_report_{result.config.client_name or 'audit'}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
    with col_info:
        st.info(
            f"Report: {result.config.report_title}  |  "
            f"{len(result.pages)} page(s)  |  "
            f"Average CQS: {result.avg_cqs}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def main():
    st.markdown('<h1>AI Citation Analyzer</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p style="color:#9ca3af">Audit how well your pages are positioned to be cited by '
        'ChatGPT, Perplexity, Google AI Overview, Gemini, Copilot, and Claude.</p>',
        unsafe_allow_html=True
    )
    st.markdown("---")

    left, right = st.columns([3, 2])

    with left:
        _render_page_config_panel()

    with right:
        audit_config = _render_audit_settings()

    st.markdown("---")

    if not st.session_state.page_configs:
        st.info("Add at least one page URL above to start an audit.")
        return

    if st.button("Run Audit", use_container_width=True, type="primary"):
        # Sync page configs with latest auditor notes (if results exist already)
        if st.session_state.audit_result:
            existing = {p.config.url: p.config.auditor_notes
                        for p in st.session_state.audit_result.pages}
            for cfg in audit_config.pages:
                if cfg.url in existing:
                    cfg.auditor_notes = existing[cfg.url]

        progress_bar = st.progress(0, text="Initializing...")
        status_text  = st.empty()

        def _progress(i, total, url, phase):
            pct = int((i / max(1, total)) * 100)
            label = f"{'Scoring' if phase == 'scoring' else 'AI Enrichment'}: {url[:50]}..."
            progress_bar.progress(min(pct, 99), text=label)
            status_text.text(label)

        with st.spinner("Running audit..."):
            result = run_audit(audit_config, progress_cb=_progress)

        progress_bar.progress(100, text="Audit complete!")
        status_text.empty()
        st.session_state.audit_result = result
        st.rerun()

    _render_results()


if __name__ == "__main__":
    main()