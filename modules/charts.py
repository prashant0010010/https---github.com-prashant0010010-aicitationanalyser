"""
charts.py — All Matplotlib chart builders for AiGeoPacific.
Each function accepts for_pdf=True to switch to print-safe white bg / dark text.
Returns BytesIO (ready for ReportLab Image or st.image).
"""

from __future__ import annotations

import io
import math
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from modules.models import (
    PageResult, AuditResult, METRIC_WEIGHTS, METRIC_SHORT_NAMES,
    SCORE_GREEN, SCORE_AMBER, SCORE_RED, GOLD, DARK_BG
)

# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _score_color(score: float, for_pdf: bool = False) -> str:
    if score >= 70:
        return SCORE_GREEN
    elif score >= 45:
        return SCORE_AMBER
    return SCORE_RED


def _fig_to_bytes(fig: plt.Figure) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
    buf.seek(0)
    plt.close(fig)
    return buf


def _apply_theme(ax: plt.Axes, fig: plt.Figure, for_pdf: bool) -> None:
    bg = "white" if for_pdf else DARK_BG
    fg = "#111111" if for_pdf else "#e5e7eb"
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    ax.tick_params(colors=fg, labelsize=8)
    ax.xaxis.label.set_color(fg)
    ax.yaxis.label.set_color(fg)
    ax.title.set_color(fg)
    for spine in ax.spines.values():
        spine.set_edgecolor("#cccccc" if for_pdf else "#374151")


# ──────────────────────────────────────────────────────────────────────────────
# 1. RADAR CHART — 16 metrics for one page
# ──────────────────────────────────────────────────────────────────────────────

def make_radar_chart(page: PageResult, for_pdf: bool = False) -> io.BytesIO:
    metrics = list(METRIC_SHORT_NAMES.values())
    values  = [page.scores.as_dict[k] for k in METRIC_WEIGHTS.keys()]
    N = len(metrics)

    angles = [n / N * 2 * math.pi for n in range(N)]
    angles += angles[:1]
    values_plot = values + values[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    bg = "white" if for_pdf else DARK_BG
    fg = "#111111" if for_pdf else "#e5e7eb"
    grid_c = "#cccccc" if for_pdf else "#374151"

    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metrics, size=6, color=fg)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(["25", "50", "75", "100"], size=5, color=fg)
    ax.yaxis.set_tick_params(labelcolor=fg)
    ax.grid(color=grid_c, linewidth=0.5)
    ax.spines["polar"].set_color(grid_c)

    # Fill area
    ax.fill(angles, values_plot, alpha=0.25, color=GOLD)
    ax.plot(angles, values_plot, color=GOLD, linewidth=1.5)

    ax.set_title(f"CQS: {page.scores.cqs}", color=fg, fontsize=10, pad=12, fontweight="bold")
    return _fig_to_bytes(fig)


# ──────────────────────────────────────────────────────────────────────────────
# 2. CQS BAR CHART — all pages horizontal
# ──────────────────────────────────────────────────────────────────────────────

def make_cqs_bar_chart(result: AuditResult, for_pdf: bool = False) -> io.BytesIO:
    pages  = result.pages
    labels = [p.title[:35] for p in pages]
    scores = [p.scores.cqs for p in pages]
    colors = [_score_color(s) for s in scores]

    fig_h = max(2.5, len(pages) * 0.55 + 1)
    fig, ax = plt.subplots(figsize=(7, fig_h))
    _apply_theme(ax, fig, for_pdf)

    bars = ax.barh(labels, scores, color=colors, height=0.55, edgecolor="none")

    fg = "#111111" if for_pdf else "#e5e7eb"
    for bar, score in zip(bars, scores):
        ax.text(
            bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
            f"{score}", va="center", ha="left", fontsize=9, color=fg, fontweight="bold"
        )

    ax.set_xlim(0, 110)
    ax.set_xlabel("Citation Quality Score (CQS)", color=fg, fontsize=9)
    ax.axvline(70, color=SCORE_GREEN, linestyle="--", linewidth=1, alpha=0.7, label="Strong (70+)")
    ax.axvline(45, color=SCORE_AMBER, linestyle="--", linewidth=1, alpha=0.7, label="Fair (45+)")
    ax.legend(fontsize=7, framealpha=0.3, labelcolor=fg)

    plt.tight_layout()
    return _fig_to_bytes(fig)


# ──────────────────────────────────────────────────────────────────────────────
# 3. METRIC HEATMAP — 16 metrics × n pages
# ──────────────────────────────────────────────────────────────────────────────

def make_metric_heatmap(result: AuditResult, for_pdf: bool = False) -> io.BytesIO:
    pages   = result.pages
    metrics = list(METRIC_WEIGHTS.keys())
    short   = list(METRIC_SHORT_NAMES.values())

    data = np.array([[p.scores.as_dict[m] for p in pages] for m in metrics])
    fig_w = max(5, len(pages) * 1.4 + 3)
    fig, ax = plt.subplots(figsize=(fig_w, 7))

    bg = "white" if for_pdf else DARK_BG
    fg = "#111111" if for_pdf else "#e5e7eb"
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    im = ax.imshow(data, aspect="auto", cmap="RdYlGn", vmin=0, vmax=100)
    plt.colorbar(im, ax=ax, fraction=0.02, pad=0.01).ax.tick_params(labelsize=7)

    ax.set_yticks(range(len(short)))
    ax.set_yticklabels(short, fontsize=7, color=fg)
    ax.set_xticks(range(len(pages)))
    ax.set_xticklabels([p.title[:20] for p in pages], rotation=30, ha="right", fontsize=7, color=fg)
    ax.tick_params(colors=fg)

    # Cell annotations
    for row in range(len(metrics)):
        for col in range(len(pages)):
            val = data[row, col]
            ax.text(col, row, f"{val:.0f}", ha="center", va="center",
                    fontsize=6.5, color="white" if val < 50 else "#111111", fontweight="bold")

    ax.set_title("Score Heatmap — All Pages × All Metrics", color=fg, fontsize=10, pad=8)
    plt.tight_layout()
    return _fig_to_bytes(fig)


# ──────────────────────────────────────────────────────────────────────────────
# 4. LLM BAR CHART — citation probabilities for one page
# ──────────────────────────────────────────────────────────────────────────────

def make_llm_bar(page: PageResult, for_pdf: bool = False) -> io.BytesIO:
    estimates = page.llm_estimates
    if not estimates:
        fig, ax = plt.subplots(figsize=(5, 2))
        ax.text(0.5, 0.5, "No LLM data", ha="center", va="center")
        return _fig_to_bytes(fig)

    labels = [e.model.replace(" (GPT-4o)", "").replace(" (Anthropic)", "") for e in estimates]
    probs  = [e.probability for e in estimates]
    colors = [_score_color(p) for p in probs]

    fig, ax = plt.subplots(figsize=(5.5, max(2.5, len(estimates) * 0.5 + 0.8)))
    _apply_theme(ax, fig, for_pdf)

    bars = ax.barh(labels, probs, color=colors, height=0.55, edgecolor="none")
    fg = "#111111" if for_pdf else "#e5e7eb"
    for bar, prob in zip(bars, probs):
        ax.text(
            bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
            f"{prob}%", va="center", ha="left", fontsize=8, color=fg, fontweight="bold"
        )

    ax.set_xlim(0, 115)
    ax.axvline(70, color=SCORE_GREEN, linestyle="--", linewidth=1, alpha=0.6)
    ax.set_xlabel("Citation Probability (%)", color=fg, fontsize=8)
    ax.set_title("LLM Citation Probability", color=fg, fontsize=9, pad=6)
    plt.tight_layout()
    return _fig_to_bytes(fig)


# ──────────────────────────────────────────────────────────────────────────────
# 5. TOPIC COVERAGE CHART — keyword matrix
# ──────────────────────────────────────────────────────────────────────────────

def make_topic_coverage_chart(result: AuditResult, for_pdf: bool = False) -> io.BytesIO:
    # Collect all unique keywords across all pages
    all_primary: list[str] = []
    for p in result.pages:
        all_primary.extend(p.config.primary_keywords)
    keywords = list(dict.fromkeys(all_primary))[:10]  # max 10

    if not keywords:
        fig, ax = plt.subplots(figsize=(5, 2))
        ax.text(0.5, 0.5, "No keywords configured", ha="center", va="center")
        return _fig_to_bytes(fig)

    pages = result.pages
    # Matrix: rows=keywords, cols=pages
    data = []
    for kw in keywords:
        row = []
        for p in pages:
            score = p.scores.as_dict.get("Topical Relevance", 0)
            # Check if this keyword is in this page's config
            present = any(kw.lower() in k.lower() or k.lower() in kw.lower()
                          for k in p.config.primary_keywords + p.config.secondary_keywords)
            row.append(score if present else 5.0)
        data.append(row)

    data_np = np.array(data)
    fig_w = max(4, len(pages) * 1.2 + 2)
    fig_h = max(3, len(keywords) * 0.45 + 1)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    bg = "white" if for_pdf else DARK_BG
    fg = "#111111" if for_pdf else "#e5e7eb"
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    im = ax.imshow(data_np, aspect="auto", cmap="YlOrRd", vmin=0, vmax=100)
    plt.colorbar(im, ax=ax, fraction=0.02, pad=0.01)

    ax.set_yticks(range(len(keywords)))
    ax.set_yticklabels(keywords, fontsize=7, color=fg)
    ax.set_xticks(range(len(pages)))
    ax.set_xticklabels([p.title[:18] for p in pages], rotation=25, ha="right", fontsize=7, color=fg)
    ax.tick_params(colors=fg)
    ax.set_title("Topic Coverage Matrix", color=fg, fontsize=9, pad=6)
    plt.tight_layout()
    return _fig_to_bytes(fig)


# ──────────────────────────────────────────────────────────────────────────────
# 6. WORD INDEX BAR — top 20 words, colored by relevance
# ──────────────────────────────────────────────────────────────────────────────

def make_word_index_bar(page: PageResult, for_pdf: bool = False) -> io.BytesIO:
    entries = page.word_index[:20]
    if not entries:
        fig, ax = plt.subplots(figsize=(5, 2))
        ax.text(0.5, 0.5, "No word index", ha="center", va="center")
        return _fig_to_bytes(fig)

    labels = [e.word for e in entries]
    counts = [e.count for e in entries]
    color_map = {"primary": GOLD, "secondary": "#3b82f6", "general": "#6b7280"}
    colors = [color_map.get(e.relevance, "#6b7280") for e in entries]

    fig, ax = plt.subplots(figsize=(6, max(3, len(entries) * 0.35 + 1)))
    _apply_theme(ax, fig, for_pdf)

    ax.barh(labels, counts, color=colors, height=0.6, edgecolor="none")
    fg = "#111111" if for_pdf else "#e5e7eb"

    # Legend
    legend_patches = [
        mpatches.Patch(color=GOLD, label="Primary keyword"),
        mpatches.Patch(color="#3b82f6", label="Secondary keyword"),
        mpatches.Patch(color="#6b7280", label="General term"),
    ]
    ax.legend(handles=legend_patches, fontsize=6, framealpha=0.3, labelcolor=fg)
    ax.set_xlabel("Occurrences", color=fg, fontsize=8)
    ax.set_title("Top Word Index", color=fg, fontsize=9, pad=6)
    plt.tight_layout()
    return _fig_to_bytes(fig)