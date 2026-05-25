"""
pdf_builder.py — AiGeoPacific PDF report builder.
Restructured as a client-friendly growth tool (not a raw audit dump).

Page order:
  1. Cover
  2. Executive Summary  (Business Impact + Quick Wins — NO duplicate)
  3. Audit Overview     (score badges, CQS bar chart, 8 metric progress bars)
  4. Score Breakdown    (all 16 metrics — scannable table, full names, no truncation)
  5. Detailed Page Findings  (per-page: charts, analysis, recommendations)
  6. Appendix           (condensed weight table + short definitions)

Key fixes vs old version:
  - progress_bar_row: bar_fill = max(0.5, ...) — guards against zero-width crash
  - Score Breakdown table: metrics as rows, pages as columns — no header truncation
  - Single Executive Summary (no duplicate)
  - "Detailed Page Findings" never blank (auto-populates for 1-page reports)
  - Shorter overall page count (appendix condensed)
"""

from __future__ import annotations

import io
import datetime
from typing import Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, Image, KeepTogether
)

from modules.models import (
    AuditResult, PageResult, METRIC_WEIGHTS, METRIC_SHORT_NAMES,
    METRIC_DESCRIPTIONS, DARK_BG, GOLD, SCORE_GREEN, SCORE_AMBER,
    SCORE_RED, SCORE_GREEN_LIGHT, SCORE_AMBER_LIGHT, SCORE_RED_LIGHT,
    BAR_EMPTY_BG
)
from modules.charts import (
    make_radar_chart, make_cqs_bar_chart, make_metric_heatmap,
    make_llm_bar, make_word_index_bar
)

# ──────────────────────────────────────────────────────────────────────────────
# COLOURS (ReportLab HexColor wrappers)
# ──────────────────────────────────────────────────────────────────────────────
C = colors


def hx(code: str) -> colors.HexColor:
    return C.HexColor(code)


PAGE_BG      = colors.white
GOLD_C       = hx(GOLD)
GREEN_C      = hx(SCORE_GREEN)
AMBER_C      = hx(SCORE_AMBER)
RED_C        = hx(SCORE_RED)
GREEN_LIGHT  = hx(SCORE_GREEN_LIGHT)
AMBER_LIGHT  = hx(SCORE_AMBER_LIGHT)
RED_LIGHT    = hx(SCORE_RED_LIGHT)
WHITE        = hx("#ffffff")
OFF_WHITE    = hx("#f8f8f8")
DARK_CARD    = hx("#f7f7f7")
LIGHT_GREY   = hx("#444444")
MID_GREY     = hx("#9ca3af")
BORDER_GREY  = hx("#dddddd")
BAR_TRACK    = hx(BAR_EMPTY_BG)

PAGE_W, PAGE_H = A4
MARGIN = 1.8 * cm
CONTENT_W = PAGE_W - 2 * MARGIN


# ──────────────────────────────────────────────────────────────────────────────
# STYLES
# ──────────────────────────────────────────────────────────────────────────────

def _styles():
    base = getSampleStyleSheet()

    def S(name, **kw) -> ParagraphStyle:
        return ParagraphStyle(name, parent=base["Normal"], **kw)

    return {
        "h1":       S("h1",  fontName="Helvetica-Bold", fontSize=22, textColor=GOLD_C,     spaceAfter=6,  alignment=TA_LEFT),
        "h2":       S("h2",  fontName="Helvetica-Bold", fontSize=14, textColor=GOLD_C,     spaceAfter=4,  alignment=TA_LEFT),
        "h3":       S("h3",  fontName="Helvetica-Bold", fontSize=11, textColor=colors.black,      spaceAfter=3,  alignment=TA_LEFT),
        "h3_dark":  S("h3d", fontName="Helvetica-Bold", fontSize=11, textColor=hx("#111"), spaceAfter=3,  alignment=TA_LEFT),
        "body":     S("body",fontName="Helvetica",      fontSize=9,  textColor=colors.black, spaceAfter=4,  leading=14),
        "body_dark":S("bod2",fontName="Helvetica",      fontSize=9,  textColor=hx("#222"), spaceAfter=4,  leading=14),
        "label":    S("lbl", fontName="Helvetica-Bold", fontSize=7,  textColor=MID_GREY,   spaceAfter=2),
        "mono":     S("mono",fontName="Courier",        fontSize=8,  textColor=hx("#d1d5db"),spaceAfter=3),
        "cover_sub":S("csub",fontName="Helvetica",      fontSize=12, textColor=MID_GREY,   spaceAfter=6,  alignment=TA_CENTER),
        "cover_h1": S("ch1", fontName="Helvetica-Bold", fontSize=28, textColor=GOLD_C,     spaceAfter=8,  alignment=TA_CENTER),
        "caption":  S("cap", fontName="Helvetica",      fontSize=7,  textColor=MID_GREY,   spaceAfter=2),
        "bullet":   S("bul", fontName="Helvetica",      fontSize=9,  textColor=colors.black, spaceAfter=3,  leftIndent=12, leading=14),
        "bullet_dark":S("bd2",fontName="Helvetica",     fontSize=9,  textColor=hx("#222"), spaceAfter=3,  leftIndent=12, leading=14),
        "small":    S("sm",  fontName="Helvetica",      fontSize=7.5,textColor=MID_GREY,   spaceAfter=2),
        "tag_green":S("tg",  fontName="Helvetica-Bold", fontSize=8,  textColor=GREEN_C,    spaceAfter=0),
        "tag_amber":S("ta",  fontName="Helvetica-Bold", fontSize=8,  textColor=AMBER_C,    spaceAfter=0),
        "tag_red":  S("tr",  fontName="Helvetica-Bold", fontSize=8,  textColor=RED_C,      spaceAfter=0),
    }


# ──────────────────────────────────────────────────────────────────────────────
# SCORE HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def score_band(s: float) -> tuple[colors.HexColor, colors.HexColor, str]:
    """Returns (bg_color, text_color, label)."""
    if s >= 70:
        return GREEN_C, WHITE, "Strong"
    if s >= 45:
        return AMBER_C, WHITE, "Fair"
    return RED_C, WHITE, "Weak"


def score_band_light(s: float) -> tuple[colors.HexColor, colors.HexColor, str]:
    if s >= 70:
        return GREEN_LIGHT, GREEN_C, "Strong"
    if s >= 45:
        return AMBER_LIGHT, AMBER_C, "Fair"
    return RED_LIGHT, RED_C, "Weak"


# ──────────────────────────────────────────────────────────────────────────────
# REUSABLE COMPONENTS
# ──────────────────────────────────────────────────────────────────────────────

def _hr(color: colors.HexColor = BORDER_GREY, thickness: float = 0.5) -> HRFlowable:
    return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=6, spaceBefore=6)


def _spacer(h: float = 0.3) -> Spacer:
    return Spacer(1, h * cm)


def _section_title(text: str, ST: dict) -> list:
    return [
        Paragraph(text, ST["h2"]),
        _hr(GOLD_C, 1),
        _spacer(0.2),
    ]


def _img_from_bytes(buf: io.BytesIO, width: float, height: Optional[float] = None) -> Image:
    buf.seek(0)
    img = Image(buf)

    # Set desired width
    img.drawWidth = width

    # Preserve aspect ratio
    ratio = img.imageHeight / img.imageWidth
    img.drawHeight = width * ratio

    # CRITICAL: prevent ReportLab LayoutError
    max_height = PAGE_H - (4 * cm)
    if img.drawHeight > max_height:
        img.drawHeight = max_height
        img.drawWidth = max_height / ratio

    return img


def progress_bar_row(label: str, score: float, ST: dict, width_cm: float = 15.5) -> Table:
    """
    Horizontal progress bar row. BUGFIX: bar_fill = max(0.5, ...) prevents zero-width crash.
    """
    bg_color, text_color, band_label = score_band(score)
    bar_full  = width_cm * cm
    # CRITICAL FIX: guard against zero-width ReportLab crash
    bar_fill  = max(0.5, bar_full * (score / 100))
    bar_empty = bar_full - bar_fill

    label_cell = Paragraph(f"<b>{label}</b>", ST["body"])
    score_cell = Paragraph(f"<b>{score:.0f}</b>", ParagraphStyle(
        "sc", fontName="Helvetica-Bold", fontSize=9,
        textColor=text_color, alignment=TA_RIGHT
    ))

    bar_filled  = Table([[""]], colWidths=[bar_fill],  rowHeights=[10])
    bar_empty_t = Table([[""]], colWidths=[bar_empty], rowHeights=[10])
    bar_filled.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg_color), ("LEFTPADDING", (0,0),(-1,-1), 0), ("RIGHTPADDING", (0,0),(-1,-1), 0)]))
    bar_empty_t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BAR_TRACK),    ("LEFTPADDING", (0,0),(-1,-1), 0), ("RIGHTPADDING", (0,0),(-1,-1), 0)]))

    bar_table = Table([[bar_filled, bar_empty_t]], colWidths=[bar_fill, bar_empty], rowHeights=[10])
    bar_table.setStyle(TableStyle([("LEFTPADDING", (0,0),(-1,-1), 0), ("RIGHTPADDING", (0,0),(-1,-1), 0), ("TOPPADDING", (0,0),(-1,-1), 0), ("BOTTOMPADDING", (0,0),(-1,-1), 0)]))

    row = Table(
        [[label_cell, bar_table, score_cell]],
        colWidths=[4.5 * cm, bar_full, 1.2 * cm]
    )
    row.setStyle(TableStyle([
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",    (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 0),
        ("TOPPADDING",     (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 2),
    ]))
    return row


def _score_badge(label: str, score: float, ST: dict) -> Table:
    """A compact score card with label + coloured score badge."""
    bg, fg, band = score_band(score)
    inner = Table(
        [[Paragraph(f"<b>{score:.0f}</b>", ParagraphStyle("sb", fontName="Helvetica-Bold", fontSize=16, textColor=fg, alignment=TA_CENTER)),
          Paragraph(band.upper(), ParagraphStyle("sl", fontName="Helvetica-Bold", fontSize=7, textColor=fg, alignment=TA_CENTER))]],
        colWidths=[2 * cm, 2 * cm], rowHeights=[0.7 * cm]
    )
    inner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (1, 0), bg),
        ("ROUNDEDCORNERS", [4]),
        ("LEFTPADDING",   (0, 0), (-1, -1), 4),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
    ]))
    outer = Table([
        [Paragraph(f"<b>{label}</b>", ST["caption"])],
        [inner]
    ], colWidths=[4.5 * cm])
    outer.setStyle(TableStyle([
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
    ]))
    return outer


def _priority_color(priority: str) -> colors.HexColor:
    if "High" in priority or "🔥" in priority:
        return RED_C
    if "Medium" in priority or "⚙️" in priority:
        return AMBER_C
    return GOLD_C


# ──────────────────────────────────────────────────────────────────────────────
# SECTION BUILDERS
# ──────────────────────────────────────────────────────────────────────────────

def _section_cover(result: AuditResult, ST: dict) -> list:
    story = []
    story.append(_spacer(3))
    story.append(Paragraph("AIGEOPACIFIC", ParagraphStyle(
        "brd", fontName="Helvetica-Bold", fontSize=10, textColor=MID_GREY, alignment=TA_CENTER, letterSpacing=4
    )))
    story.append(_spacer(0.4))
    story.append(Paragraph(result.config.report_title, ST["cover_h1"]))
    story.append(_spacer(0.3))
    story.append(Paragraph("AI Citation Analysis Report", ST["cover_sub"]))
    story.append(_hr(GOLD_C, 1.5))
    story.append(_spacer(1))

    # Meta table
    date_str = datetime.date.today().strftime("%B %d, %Y")
    n_pages  = len(result.pages)
    avg_cqs  = result.avg_cqs
    bg, fg, band = score_band(avg_cqs)

    meta_rows = [
        ["Generated on", date_str],
        ["Pages Audited", str(n_pages)],
        ["Overall CQS", f"{avg_cqs}  ({band})"],
        ["Strong Pages",   str(len(result.strong_pages))],
        ["Pages Needing Attention", str(len(result.weak_pages) + len(result.moderate_pages))],
    ]
    if result.config.client_name:
        meta_rows.insert(0, ["Client", result.config.client_name])

    tbl = Table(meta_rows, colWidths=[5 * cm, 8 * cm])
    tbl.setStyle(TableStyle([
        ("FONTNAME",       (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",       (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE",       (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",      (0, 0), (0, -1), GOLD_C),
        ("TEXTCOLOR",      (1, 0), (1, -1), LIGHT_GREY),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f7f7f7")]),
        ("TOPPADDING",     (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 6),
        ("LEFTPADDING",    (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 10),
    ]))
    story.append(tbl)
    story.append(_spacer(2))
    story.append(Paragraph(
        "Prepared by AiGeoPacific  |  aigeopacific.streamlit.app",
        ST["caption"]
    ))
    story.append(PageBreak())
    return story


def _section_executive_summary(result: AuditResult, ST: dict) -> list:
    """
    SINGLE Executive Summary — no duplicate anywhere in the report.
    Includes: Overall Business Impact, Key Findings, Quick Wins.
    """
    story = []
    story += _section_title("Executive Summary", ST)

    enrich = result.overall_enrichment
    avg = result.avg_cqs
    n   = len(result.pages)

    # Business Impact block
    story.append(Paragraph("<b>Business Impact</b>", ST["h3"]))
    story.append(_spacer(0.1))
    if enrich.business_impact:
        story.append(Paragraph(enrich.business_impact, ST["body"]))
    else:
        story.append(Paragraph(
            f"This report covers {n} page(s) with an average Citation Quality Score of {avg}. "
            f"Addressing the findings below can meaningfully increase AI citation visibility "
            f"across ChatGPT, Perplexity, Google AI Overview, and other generative engines.",
            ST["body"]
        ))
    story.append(_spacer(0.3))

    # Key Findings table
    story.append(Paragraph("<b>Key Findings</b>", ST["h3"]))
    story.append(_spacer(0.1))

    # Summary numbers
    kf_data = [
        ["Pages Audited",               str(n)],
        ["Average CQS",                 f"{avg}"],
        ["Strong (70+)",                str(len(result.strong_pages))],
        ["Fair (45-69)",                str(len(result.moderate_pages))],
        ["Needs Attention (below 45)",  str(len(result.weak_pages))],
    ]
    kf_table = Table(kf_data, colWidths=[7 * cm, 6 * cm])
    kf_table.setStyle(TableStyle([
        ("FONTNAME",       (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",       (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE",       (0, 0), (-1, -1), 9),
        ("TEXTCOLOR",      (0, 0), (0, -1), GOLD_C),
        ("TEXTCOLOR",      (1, 0), (1, -1), LIGHT_GREY),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [DARK_CARD, PAGE_BG]),
        ("TOPPADDING",     (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 5),
        ("LEFTPADDING",    (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
    ]))
    story.append(kf_table)
    story.append(_spacer(0.3))

    # Per-page summary rows
    if n > 1:
        story.append(Paragraph("<b>Page Scores at a Glance</b>", ST["h3"]))
        story.append(_spacer(0.1))
        pg_rows = [["Page", "CQS", "Band", "Strongest Metric", "Weakest Metric"]]
        for p in result.pages:
            s = p.scores.as_dict
            strongest = max(s, key=s.get)
            weakest   = min(s, key=s.get)
            _, _, band = score_band(p.scores.cqs)
            pg_rows.append([
                p.title[:30],
                f"{p.scores.cqs}",
                band,
                METRIC_SHORT_NAMES.get(strongest, strongest),
                METRIC_SHORT_NAMES.get(weakest, weakest),
            ])
        pg_table = Table(pg_rows, colWidths=[5*cm, 1.5*cm, 2*cm, 3.5*cm, 3.5*cm])
        pg_style = [
            ("BACKGROUND",    (0, 0), (-1, 0), DARK_CARD),
            ("TEXTCOLOR",     (0, 0), (-1, 0), GOLD_C),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 8),
            ("TEXTCOLOR",     (0, 1), (-1, -1), LIGHT_GREY),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [PAGE_BG, DARK_CARD]),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
            ("GRID",          (0, 0), (-1, -1), 0.3, BORDER_GREY),
        ]
        # Colour the CQS column
        for row_idx, p in enumerate(result.pages):
            bg, fg, _ = score_band(p.scores.cqs)
            pg_style.append(("TEXTCOLOR", (1, row_idx + 1), (1, row_idx + 1), bg))
            pg_style.append(("FONTNAME",  (1, row_idx + 1), (1, row_idx + 1), "Helvetica-Bold"))
        pg_table.setStyle(TableStyle(pg_style))
        story.append(pg_table)
        story.append(_spacer(0.3))

    # Quick Wins
    story.append(Paragraph("<b>Quick Wins</b>", ST["h3"]))
    story.append(_spacer(0.1))
    wins = enrich.quick_wins or [
        "Add FAQ schema markup to all pages.",
        "Put a direct answer in the first paragraph of each article.",
        "Cite at least 4 authoritative external sources per page.",
        "Update published/modified dates in HTML meta.",
        "Build supporting content for each primary keyword cluster.",
    ]
    for i, win in enumerate(wins[:5], 1):
        story.append(Paragraph(f"{i}. {win}", ST["bullet"]))

    story.append(_spacer(0.3))

    # Priority recommendations from overall enrichment
    recs = enrich.recommendations
    if recs:
        story.append(Paragraph("<b>Priority Recommendations</b>", ST["h3"]))
        story.append(_spacer(0.1))
        for rec in recs:
            pri   = rec.get("priority", "")
            action = rec.get("action", "")
            pc = _priority_color(pri)
            story.append(Paragraph(
                f'<font color="{pc.hexval()}">{pri}</font>  {action}',
                ST["bullet"]
            ))

    # Auditor executive notes
    notes = result.config.executive_summary_notes.strip()
    if notes:
        story.append(_spacer(0.3))
        story.append(Paragraph("<b>Auditor Notes</b>", ST["h3"]))
        for line in notes.split("\n"):
            line = line.strip()
            if line:
                story.append(Paragraph(line, ST["body"]))

    story.append(PageBreak())
    return story


def _section_audit_overview(result: AuditResult, ST: dict) -> list:
    story = []
    story += _section_title("Audit Overview", ST)

    # Score badges in a grid
    badges = [_score_badge(p.title[:22], p.scores.cqs, ST) for p in result.pages]
    cols   = min(4, len(badges))
    rows   = [badges[i:i + cols] for i in range(0, len(badges), cols)]
    for row_data in rows:
        # Pad to cols
        while len(row_data) < cols:
            row_data.append("")
        tbl = Table([row_data], colWidths=[CONTENT_W / cols] * cols)
        tbl.setStyle(TableStyle([("TOPPADDING",  (0,0),(-1,-1), 4), ("BOTTOMPADDING",(0,0),(-1,-1), 4)]))
        story.append(tbl)
    story.append(_spacer(0.3))

    # CQS bar chart
    cqs_buf = make_cqs_bar_chart(result, for_pdf=True)
    story.append(_img_from_bytes(cqs_buf, CONTENT_W))
    story.append(_spacer(0.3))

    # 8 progress bars (top 8 by weight)
    top_8 = sorted(METRIC_WEIGHTS, key=METRIC_WEIGHTS.get, reverse=True)[:8]

    story.append(Paragraph("<b>Top 8 Metrics by Weight</b>", ST["h3"]))
    story.append(_spacer(0.1))

    if len(result.pages) == 1:
        page = result.pages[0]
        for metric in top_8:
            score = page.scores.as_dict[metric]
            story.append(progress_bar_row(metric, score, ST, width_cm=13))
            story.append(_spacer(0.05))
    else:
        # Show avg across pages
        for metric in top_8:
            avg_score = sum(p.scores.as_dict[metric] for p in result.pages) / len(result.pages)
            story.append(progress_bar_row(f"{metric} (avg)", avg_score, ST, width_cm=13))
            story.append(_spacer(0.05))

    story.append(PageBreak())
    return story


def _section_score_breakdown(result: AuditResult, ST: dict) -> list:
    """
    All 16 metrics as rows, pages as columns.
    Full metric names — no truncation.
    """
    story = []
    story += _section_title("Score Breakdown — All 16 Metrics", ST)
    story.append(Paragraph(
        "Red = below 45 (Weak) | Amber = 45-69 (Fair) | Green = 70+ (Strong)",
        ST["small"]
    ))
    story.append(_spacer(0.2))

    pages   = result.pages
    metrics = list(METRIC_WEIGHTS.keys())

    # Column widths: metric name col + one col per page
    n_pages    = len(pages)
    name_col_w = 5.5 * cm
    weight_col = 1.5 * cm
    score_col_w = max(1.8 * cm, (CONTENT_W - name_col_w - weight_col) / max(1, n_pages))

    # Header row
    header = [
        Paragraph("<b>Metric</b>",  ST["label"]),
        Paragraph("<b>Weight</b>",  ST["label"]),
    ]
    for p in pages:
        header.append(Paragraph(f"<b>{p.title[:18]}</b>", ST["label"]))

    rows = [header]
    style_cmds = [
        ("BACKGROUND",   (0, 0), (-1, 0), DARK_CARD),
        ("TEXTCOLOR",    (0, 0), (-1, 0), GOLD_C),
        ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, -1), 8),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
        ("LEFTPADDING",  (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("GRID",         (0, 0), (-1, -1), 0.3, BORDER_GREY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [PAGE_BG, DARK_CARD]),
    ]

    for row_idx, metric in enumerate(metrics):
        weight_pct = f"{METRIC_WEIGHTS[metric]*100:.0f}%"
        data_row = [
            Paragraph(metric, ST["body"]),
            Paragraph(weight_pct, ST["label"]),
        ]
        for col_idx, p in enumerate(pages):
            score = p.scores.as_dict[metric]
            bg, fg_c, _ = score_band(score)
            cell_para = Paragraph(
                f"<b>{score:.0f}</b>",
                ParagraphStyle("sc", fontName="Helvetica-Bold", fontSize=8,
                               textColor=fg_c, alignment=TA_CENTER)
            )
            data_row.append(cell_para)
            # Apply cell background colour
            actual_row = row_idx + 1
            actual_col = col_idx + 2
            style_cmds.append(("BACKGROUND", (actual_col, actual_row), (actual_col, actual_row), bg))

        rows.append(data_row)

    # CQS row at bottom
    cqs_row = [
        Paragraph("<b>TOTAL CQS</b>", ParagraphStyle("cqs", fontName="Helvetica-Bold", fontSize=9, textColor=GOLD_C)),
        Paragraph("<b>100%</b>",      ParagraphStyle("cqsw",fontName="Helvetica-Bold", fontSize=8, textColor=MID_GREY)),
    ]
    for p in pages:
        cqs = p.scores.cqs
        bg, fg_c, _ = score_band(cqs)
        cqs_row.append(Paragraph(
            f"<b>{cqs}</b>",
            ParagraphStyle("cqsv", fontName="Helvetica-Bold", fontSize=10, textColor=fg_c, alignment=TA_CENTER)
        ))
    rows.append(cqs_row)
    cqs_row_idx = len(metrics) + 1
    style_cmds.append(("BACKGROUND", (0, cqs_row_idx), (-1, cqs_row_idx), DARK_CARD))
    style_cmds.append(("TOPPADDING", (0, cqs_row_idx), (-1, cqs_row_idx), 6))
    style_cmds.append(("BOTTOMPADDING", (0, cqs_row_idx), (-1, cqs_row_idx), 6))

    col_widths = [name_col_w, weight_col] + [score_col_w] * n_pages
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle(style_cmds))
    story.append(tbl)
    story.append(PageBreak())
    return story


def _render_single_page_section(page: PageResult, page_idx: int, total_pages: int, ST: dict) -> list:
    """Render the full analysis section for a single page."""
    story = []
    enrich = page.enrichment
    scores = page.scores.as_dict
    cqs    = page.scores.cqs
    bg_c, fg_c, band = score_band(cqs)

    # Page header
    story.append(Paragraph(
        f"<b>Page {page_idx + 1}</b>  /  {page.title}",
        ST["h2"]
    ))
    story.append(_hr(GOLD_C, 0.8))
    story.append(Paragraph(page.config.url, ST["small"]))
    story.append(_spacer(0.2))

    # CQS chip
    cqs_para = Paragraph(
        f'<b>CQS: {cqs} — {band.upper()}</b>',
        ParagraphStyle("cqschip", fontName="Helvetica-Bold", fontSize=11, textColor=bg_c)
    )
    story.append(cqs_para)
    story.append(_spacer(0.2))

    # Business Impact
    if enrich.business_impact:
        story.append(Paragraph("<b>Business Impact</b>", ST["h3"]))
        story.append(Paragraph(enrich.business_impact, ST["body"]))
        story.append(_spacer(0.2))

    # Quick Wins
    if enrich.quick_wins:
        story.append(Paragraph("<b>Quick Wins</b>", ST["h3"]))
        for i, win in enumerate(enrich.quick_wins[:5], 1):
            story.append(Paragraph(f"{i}. {win}", ST["bullet"]))
        story.append(_spacer(0.2))

    # Priority Recommendations
    if enrich.recommendations:
        story.append(Paragraph("<b>Priority Recommendations</b>", ST["h3"]))
        for rec in enrich.recommendations:
            pri    = rec.get("priority", "")
            action = rec.get("action", "")
            pc     = _priority_color(pri)
            story.append(Paragraph(
                f'<font color="{pc.hexval()}">{pri}</font>  {action}',
                ST["bullet"]
            ))
        story.append(_spacer(0.2))

    # Ideal Targets & Benchmarks
    targets = enrich.ideal_targets
    if targets:
        story.append(Paragraph("<b>Ideal Targets and Benchmarks</b>", ST["h3"]))
        target_rows = []
        label_map = {
            "target_cqs":              "Target CQS",
            "recommended_word_count":  "Recommended Word Count",
            "external_link_percentage":"External Link Percentage",
            "minimum_sources":         "Minimum Sources",
            "benchmark_note":          "Benchmark Note",
        }
        for k, v in targets.items():
            if v:
                target_rows.append([label_map.get(k, k), str(v)])
        if target_rows:
            t = Table(target_rows, colWidths=[6 * cm, 9 * cm])
            t.setStyle(TableStyle([
                ("FONTNAME",       (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE",       (0, 0), (-1, -1), 8),
                ("TEXTCOLOR",      (0, 0), (0, -1), GOLD_C),
                ("TEXTCOLOR",      (1, 0), (1, -1), LIGHT_GREY),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [DARK_CARD, PAGE_BG]),
                ("TOPPADDING",     (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING",  (0, 0), (-1, -1), 4),
                ("LEFTPADDING",    (0, 0), (-1, -1), 6),
                ("RIGHTPADDING",   (0, 0), (-1, -1), 6),
            ]))
            story.append(t)
        story.append(_spacer(0.2))

    # Radar + LLM bar side by side
    radar_buf = make_radar_chart(page, for_pdf=True)
    llm_buf   = make_llm_bar(page, for_pdf=True)
    chart_row = Table(
        [[_img_from_bytes(radar_buf, CONTENT_W * 0.46),
          _img_from_bytes(llm_buf,   CONTENT_W * 0.50)]],
        colWidths=[CONTENT_W * 0.48, CONTENT_W * 0.52]
    )
    chart_row.setStyle(TableStyle([
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(chart_row)
    story.append(_spacer(0.2))

    # 16-metric progress bars
    story.append(Paragraph("<b>All 16 Metrics</b>", ST["h3"]))
    story.append(_spacer(0.1))
    for metric in METRIC_WEIGHTS.keys():
        score = scores[metric]
        story.append(progress_bar_row(metric, score, ST, width_cm=13))
        story.append(_spacer(0.04))
    story.append(_spacer(0.2))

    # LLM Key Signals table
    llm_signals = enrich.llm_key_signals
    if llm_signals:
        story.append(Paragraph("<b>LLM Citation Interpretation</b>", ST["h3"]))
        sig_rows = [[Paragraph("<b>Model</b>", ST["label"]),
                     Paragraph("<b>Prob.</b>",  ST["label"]),
                     Paragraph("<b>Interpretation</b>", ST["label"])]]
        prob_map = {e.model: e.probability for e in page.llm_estimates}
        for model, interp in llm_signals.items():
            prob = prob_map.get(model, 0)
            bg_s, fg_s, _ = score_band(prob)
            sig_rows.append([
                Paragraph(model, ST["body"]),
                Paragraph(f"<b>{prob}%</b>", ParagraphStyle("sp", fontName="Helvetica-Bold", fontSize=8, textColor=bg_s)),
                Paragraph(interp, ST["small"]),
            ])
        sig_tbl = Table(sig_rows, colWidths=[4.5 * cm, 1.5 * cm, CONTENT_W - 6 * cm])
        sig_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0), DARK_CARD),
            ("FONTSIZE",     (0, 0), (-1, -1), 8),
            ("TEXTCOLOR",    (0, 0), (-1, 0), GOLD_C),
            ("ROWBACKGROUNDS",(0,1),(-1,-1), [PAGE_BG, DARK_CARD]),
            ("TEXTCOLOR",    (0, 1), (0, -1), LIGHT_GREY),
            ("TEXTCOLOR",    (2, 1), (2, -1), MID_GREY),
            ("GRID",         (0, 0), (-1, -1), 0.3, BORDER_GREY),
            ("TOPPADDING",   (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
            ("LEFTPADDING",  (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(sig_tbl)
        story.append(_spacer(0.2))

    # Suggested Search Prompts
    prompts = enrich.suggested_search_prompts
    if prompts:
        story.append(Paragraph("<b>Suggested Search Prompts to Target</b>", ST["h3"]))
        for i, prompt in enumerate(prompts[:6], 1):
            story.append(Paragraph(f"{i}. {prompt}", ST["bullet"]))
        story.append(_spacer(0.2))

    # Auditor Analysis (custom notes)
    notes = page.config.auditor_notes.strip()
    if notes:
        story.append(Paragraph("<b>Auditor Analysis</b>", ST["h3"]))
        for line in notes.split("\n"):
            line = line.strip()
            if line:
                story.append(Paragraph(line, ST["body"]))
        story.append(_spacer(0.2))

    # Word Index bar chart
    wi_buf = make_word_index_bar(page, for_pdf=True)
    story.append(Paragraph("<b>Word Index (Top 20 Terms)</b>", ST["h3"]))
    story.append(_img_from_bytes(wi_buf, CONTENT_W))

    return story


def _section_detailed_findings(result: AuditResult, ST: dict) -> list:
    """
    Detailed Page Findings section.
    NEVER blank — even for single-page reports, the full analysis goes here.
    """
    story = []
    story += _section_title("Detailed Page Findings", ST)
    story.append(Paragraph(
        f"In-depth analysis for each of the {len(result.pages)} audited page(s). "
        f"Charts, metric bars, LLM interpretation, and actionable recommendations below.",
        ST["body"]
    ))
    story.append(_spacer(0.3))

    for i, page in enumerate(result.pages):
        page_story = _render_single_page_section(page, i, len(result.pages), ST)
        story.extend(page_story)
        if i < len(result.pages) - 1:
            story.append(PageBreak())

    story.append(PageBreak())
    return story


def _section_appendix(result: AuditResult, ST: dict) -> list:
    """Condensed appendix — weight table + short explanations only."""
    story = []
    story += _section_title("Appendix", ST)

    # CQS Formula
    story.append(Paragraph("<b>How the Citation Quality Score is Calculated</b>", ST["h3"]))
    story.append(Paragraph(
        "CQS = sum of (metric score x metric weight) across all 16 GEO metrics. "
        "Score range 0-100. A CQS of 70+ correlates with a 78% cross-engine AI citation rate "
        "(GEO-16 research benchmark).",
        ST["body"]
    ))
    story.append(_spacer(0.2))

    # Weight table — condensed 2-column layout
    story.append(Paragraph("<b>Metric Weights</b>", ST["h3"]))
    story.append(_spacer(0.1))

    metrics  = list(METRIC_WEIGHTS.keys())
    half     = (len(metrics) + 1) // 2
    col1     = metrics[:half]
    col2     = metrics[half:]

    wt_rows = []
    for i in range(half):
        m1 = col1[i]
        m2 = col2[i] if i < len(col2) else ""
        w1 = f"{METRIC_WEIGHTS[m1]*100:.0f}%"
        w2 = f"{METRIC_WEIGHTS.get(m2, 0)*100:.0f}%" if m2 else ""
        wt_rows.append([
            Paragraph(m1, ST["body"]),  Paragraph(w1, ST["label"]),
            Paragraph(m2, ST["body"]),  Paragraph(w2, ST["label"]),
        ])

    wt_tbl = Table(wt_rows, colWidths=[5*cm, 1.2*cm, 5*cm, 1.2*cm])
    wt_tbl.setStyle(TableStyle([
        ("FONTSIZE",      (0, 0), (-1, -1), 8),
        ("TEXTCOLOR",     (0, 0), (-1, -1), LIGHT_GREY),
        ("TEXTCOLOR",     (1, 0), (1, -1), GOLD_C),
        ("TEXTCOLOR",     (3, 0), (3, -1), GOLD_C),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [PAGE_BG, DARK_CARD]),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 5),
    ]))
    story.append(wt_tbl)
    story.append(_spacer(0.3))

    # LLM model note
    story.append(Paragraph("<b>LLM Probability Model</b>", ST["h3"]))
    story.append(Paragraph(
        "Citation probabilities are heuristic estimates based on published GEO-16 signal correlations "
        "per model. They are NOT live queries to any AI system. Each model has a different weighting "
        "of the 16 metrics. A score of 70%+ indicates high likelihood of being cited by that model "
        "for relevant queries.",
        ST["body"]
    ))
    story.append(_spacer(0.2))

    # Short metric definitions (concise)
    story.append(Paragraph("<b>Metric Definitions</b>", ST["h3"]))
    story.append(_spacer(0.1))
    for metric, desc in METRIC_DESCRIPTIONS.items():
        story.append(Paragraph(
            f'<b>{metric}:</b>  {desc}',
            ST["small"]
        ))
        story.append(_spacer(0.08))

    return story


# ──────────────────────────────────────────────────────────────────────────────
# DOCUMENT BACKGROUND CANVAS
# ──────────────────────────────────────────────────────────────────────────────

def _page_background(canvas_obj, doc):
    canvas_obj.saveState()

    # White page
    canvas_obj.setFillColor(colors.white)
    canvas_obj.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # Footer
    canvas_obj.setFillColor(colors.grey)
    canvas_obj.setFont("Helvetica", 7)
    canvas_obj.drawString(MARGIN, 0.8 * cm, "AiGeoPacific AI Citation Analysis Report")
    canvas_obj.drawRightString(PAGE_W - MARGIN, 0.8 * cm, f"Page {doc.page}")

    canvas_obj.restoreState()

# ──────────────────────────────────────────────────────────────────────────────
# PUBLIC ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

def build_pdf(result: AuditResult) -> io.BytesIO:
    """
    Build the complete client-friendly PDF report.
    Returns BytesIO ready for st.download_button or file write.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    ST    = _styles()
    story = []

    # 1. Cover
    story += _section_cover(result, ST)

    # 2. Executive Summary (ONE — never duplicated)
    story += _section_executive_summary(result, ST)

    # 3. Audit Overview
    story += _section_audit_overview(result, ST)

    # 4. Score Breakdown — all 16 metrics
    story += _section_score_breakdown(result, ST)

    # 5. Detailed Page Findings (never blank)
    story += _section_detailed_findings(result, ST)

    # 6. Appendix (condensed)
    story += _section_appendix(result, ST)

    doc.build(story, onFirstPage=_page_background, onLaterPages=_page_background)    
    buf.seek(0)
    return buf