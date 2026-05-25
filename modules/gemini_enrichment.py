"""
gemini_enrichment.py — Gemini AI enrichment for AiGeoPacific.
One single batched API call per report. Zero per-page calls.
Falls back to heuristic enrichment if no API key is provided.
"""

from __future__ import annotations

import json
import re
import urllib.request
import urllib.error
from typing import Callable, Optional

from modules.models import (
    AuditResult, PageResult, GeminiEnrichment, MetricScores
)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent?key={key}"
)


# ──────────────────────────────────────────────────────────────────────────────
# PAYLOAD BUILDER
# ──────────────────────────────────────────────────────────────────────────────

def _build_pages_data(result: AuditResult) -> list[dict]:
    """Build the JSON array payload for the Gemini prompt."""
    payload = []
    for i, page in enumerate(result.pages):
        scores = page.scores.as_dict
        llm_probs = {e.model: e.probability for e in page.llm_estimates}
        payload.append({
            "page_number": i + 1,
            "title": page.title,
            "url": page.config.url,
            "content_type": page.config.content_type,
            "primary_keywords": page.config.primary_keywords,
            "secondary_keywords": page.config.secondary_keywords,
            "cqs": page.scores.cqs,
            "metrics": {k: round(v, 1) for k, v in scores.items()},
            "llm_probabilities": llm_probs,
            "word_count_estimate": "medium",   # placeholder; not fetched again
            "weakest_metrics": sorted(scores, key=scores.get)[:3],
            "strongest_metrics": sorted(scores, key=scores.get, reverse=True)[:3],
        })
    return payload


# ──────────────────────────────────────────────────────────────────────────────
# PROMPT TEMPLATE
# ──────────────────────────────────────────────────────────────────────────────

PROMPT_TEMPLATE = """
You are an expert AI Citation Optimisation Analyst and business growth consultant.

Generate client-friendly, actionable content for an AI Citation Analysis Report.

Here is the dynamic data for the current report (JSON array):

{pages_data}

For EACH page in the array, AND for an overall Executive Summary (page_number: 0), generate the following in clean JSON format:

[
  {{
    "page_number": 0,
    "business_impact": "One paragraph for the overall report explaining real business gains (AI visibility, traffic, leads, credibility) based on combined CQS and patterns.",
    "quick_wins": ["3–5 easiest, fastest fixes across all pages"],
    "recommendations": [
      {{"priority": "🔥 High Impact", "action": "specific actionable step"}},
      {{"priority": "⚙️ Medium", "action": "specific actionable step"}},
      {{"priority": "🚀 Long-term", "action": "specific actionable step"}}
    ],
    "ideal_targets": {{
      "target_cqs": 75,
      "recommended_word_count": 1800,
      "external_link_percentage": "30-60%",
      "minimum_sources": 8
    }},
    "llm_key_signals": {{
      "Google AI Overview": "one short sentence on what this score means for this model",
      "ChatGPT (GPT-4o)": "...",
      "Perplexity AI": "...",
      "Google Gemini": "...",
      "Microsoft Copilot": "...",
      "Claude (Anthropic)": "..."
    }},
    "suggested_search_prompts": ["6 natural search prompts that should surface this content"]
  }},
  {{
    "page_number": 1,
    "business_impact": "Unique paragraph for this specific page...",
    "quick_wins": ["..."],
    "recommendations": [...],
    "ideal_targets": {{...}},
    "llm_key_signals": {{...}},
    "suggested_search_prompts": [...]
  }}
]

Rules:
- Make EVERY response unique to the specific page and its actual data.
- Use plain English. Explain any metric in plain terms a non-technical client understands.
- Recommendations must be concrete: not "add more citations" but "Add 4 external links to .gov or .edu sites about [topic]".
- Include benchmarks: e.g. "Industry average CQS for [content type] is ~58. Your [score] is good but below the 75+ strong threshold."
- LLM signals: one sentence per model explaining what the percentage means for that specific model (e.g. "Your 71% puts you above Perplexity's 65% citation threshold — you are likely to appear in AI answers about [topic].")
- Output ONLY valid JSON. No preamble, no markdown fences, no explanation outside the JSON array.
""".strip()


# ──────────────────────────────────────────────────────────────────────────────
# GEMINI API CALL
# ──────────────────────────────────────────────────────────────────────────────

def _call_gemini(api_key: str, prompt: str, max_tokens: int = 8000) -> str:
    url = GEMINI_API_URL.format(key=api_key)
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": 0.4,
        }
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    # Extract text from Gemini response
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _parse_gemini_response(raw: str) -> list[dict]:
    """Extract JSON array from Gemini response (strip markdown fences if present)."""
    clean = re.sub(r"```json|```", "", raw).strip()
    # Find the outermost JSON array
    start = clean.find("[")
    end = clean.rfind("]") + 1
    if start == -1 or end == 0:
        raise ValueError("No JSON array found in Gemini response")
    return json.loads(clean[start:end])


# ──────────────────────────────────────────────────────────────────────────────
# HEURISTIC FALLBACK
# ──────────────────────────────────────────────────────────────────────────────

def _heuristic_enrichment_for_page(page: PageResult, page_number: int) -> GeminiEnrichment:
    """Rule-based enrichment when Gemini API key is not provided."""
    cqs = page.scores.cqs
    scores = page.scores.as_dict
    title = page.title
    pk = page.config.primary_keywords
    topic = pk[0] if pk else "this topic"

    # Business impact
    if cqs >= 70:
        impact = (
            f"{title} is well-positioned for AI citation with a CQS of {cqs}. "
            f"Strengthening authority signals and schema markup could push visibility "
            f"above the 75+ strong threshold and drive measurable increases in AI-referred traffic."
        )
    elif cqs >= 45:
        impact = (
            f"{title} has moderate AI citation potential (CQS {cqs}). "
            f"Targeted improvements to citation density and BLUF structure could increase "
            f"AI citation probability by 15-25%, translating to additional organic reach from "
            f"generative search engines."
        )
    else:
        impact = (
            f"{title} currently scores below the AI citation threshold (CQS {cqs}). "
            f"Foundational fixes — adding external citations, improving structure, and implementing "
            f"FAQ schema — can realistically move the score above 65 within one content revision."
        )

    # Quick wins based on lowest scoring metrics
    weakest = sorted(scores, key=scores.get)[:5]
    quick_wins = []
    win_map = {
        "BLUF Score":           f"Add a 2-3 sentence answer about {topic} in the very first paragraph.",
        "Schema Signals":       "Add FAQ schema (JSON-LD) with 5 questions your audience asks about this topic.",
        "Citation Density":     f"Add 4-6 citations to authoritative sources about {topic}.",
        "Authority Signal":     "Link to at least 2 .gov, .edu, or high-DA industry sources.",
        "GEO/AI Readiness":     "Add a FAQ section (minimum 5 Q&A pairs) near the bottom of the page.",
        "Earned Media Signals": "Share the page on Reddit and Quora in relevant communities.",
        "Source Diversity":     "Cite sources from at least 5 different external domains.",
        "Content Depth":        f"Expand coverage of secondary topics related to {topic}.",
        "Metadata Freshness":   "Add or update the published/modified date in your HTML meta tags.",
        "Content Freshness":    f"Reference current year statistics or recent developments in {topic}.",
        "Topical Relevance":    f"Use your primary keywords ({', '.join(pk[:2]) if pk else topic}) more naturally in headings.",
        "Readability":          "Shorten sentences to average 15-18 words. Use subheadings every 200-300 words.",
        "Structure Score":      "Add at least 3 H2 headings and 2 H3 subheadings to improve content hierarchy.",
        "Link Ratio":           "Adjust link balance — aim for 30-60% of links pointing to external sources.",
        "Unsupported Claims":   "Add a citation for every factual claim. Aim for 1 citation per 200 words.",
        "Citation Placement":   "Ensure citations appear in the intro, mid-body, and conclusion sections.",
    }
    for m in weakest:
        if m in win_map:
            quick_wins.append(win_map[m])
    quick_wins = quick_wins[:5]

    # Priority recommendations
    recs = []
    if weakest:
        recs.append({"priority": "🔥 High Impact", "action": win_map.get(weakest[0], f"Improve {weakest[0]}.")})
    if len(weakest) > 1:
        recs.append({"priority": "⚙️ Medium", "action": win_map.get(weakest[1], f"Improve {weakest[1]}.")})
    recs.append({"priority": "🚀 Long-term", "action": f"Build topical authority for {topic} with a content cluster of 3-5 supporting articles."})

    # Ideal targets
    content_type = page.config.content_type
    wc_targets = {"blog": 1600, "product": 800, "landing": 600, "docs": 1200, "news": 900}
    ideal_targets = {
        "target_cqs": 75,
        "recommended_word_count": wc_targets.get(content_type, 1500),
        "external_link_percentage": "30-60%",
        "minimum_sources": 6,
        "benchmark_note": f"Industry average CQS for {content_type} pages is ~58. Strong threshold is 75+."
    }

    # LLM signals
    llm_signals = {}
    for est in page.llm_estimates:
        p = est.probability
        if p >= 70:
            quality = "strong — you are likely to appear in AI answers"
        elif p >= 50:
            quality = "moderate — you may appear for specific queries"
        else:
            quality = "below threshold — improvements needed to be cited"
        llm_signals[est.model] = f"Your {p}% probability is {quality} on {est.model}."

    # Search prompts
    search_prompts = []
    if pk:
        search_prompts = [
            f"What is {pk[0]}?",
            f"How does {pk[0]} work?",
            f"Best practices for {pk[0]}",
            f"{pk[0]} explained simply",
            f"Why does {pk[0]} matter?",
            f"Complete guide to {pk[0]}",
        ]
    else:
        search_prompts = [
            "How to improve AI citation visibility",
            "Best practices for AI-ready content",
            "What makes content appear in AI answers",
            "GEO optimisation guide",
            "How to get cited by ChatGPT and Perplexity",
            "AI overview optimisation strategies",
        ]

    return GeminiEnrichment(
        business_impact=impact,
        quick_wins=quick_wins,
        recommendations=recs,
        ideal_targets=ideal_targets,
        llm_key_signals=llm_signals,
        suggested_search_prompts=search_prompts,
    )


def _heuristic_overall_enrichment(result: AuditResult) -> GeminiEnrichment:
    avg = result.avg_cqs
    n = len(result.pages)
    strong = len(result.strong_pages)
    weak = len(result.weak_pages)

    impact = (
        f"This audit covers {n} page{'s' if n != 1 else ''} with an average Citation Quality Score of {avg}. "
        f"{strong} page{'s are' if strong != 1 else ' is'} performing above the 70+ threshold "
        f"and {weak} page{'s need' if weak != 1 else ' needs'} foundational improvements. "
        f"Prioritising the quick wins below can lift overall AI citation visibility within 4-6 weeks."
    )

    all_quick_wins = [
        "Implement FAQ schema (JSON-LD) on all audited pages.",
        "Add BLUF answers in the first paragraph of every article.",
        "Cite at least 4 authoritative external sources per page.",
        "Update all meta published/modified dates to current.",
        "Build topical authority with supporting cluster content.",
    ]

    recs = [
        {"priority": "🔥 High Impact", "action": "Add FAQ schema markup to all pages — this single change improves Google AI Overview and Perplexity citation probability by up to 20%."},
        {"priority": "⚙️ Medium", "action": "Refresh citation links on weaker pages with high-DA sources (.gov, .edu, or industry authorities)."},
        {"priority": "🚀 Long-term", "action": "Develop a topic cluster strategy — create 3-5 supporting articles per primary topic to build AI-recognisable topical authority."},
    ]

    overall_llm_signals = {
        "Google AI Overview": f"Average {avg}% across pages — FAQ schema and freshness signals will most improve Google AI visibility.",
        "ChatGPT (GPT-4o)":   f"Authority signals are the primary driver for GPT-4o. High-DA citations will lift this score.",
        "Perplexity AI":      f"BLUF structure and citation density are key for Perplexity. Add direct answers in first paragraphs.",
        "Google Gemini":      f"Schema markup and topical relevance drive Gemini citations. Structured data is highest priority.",
        "Microsoft Copilot":  f"Copilot favours well-structured, authoritative content. Improve heading hierarchy and source quality.",
        "Claude (Anthropic)": f"Content depth and readability drive Claude citations. Expand topic coverage and simplify writing.",
    }

    return GeminiEnrichment(
        business_impact=impact,
        quick_wins=all_quick_wins,
        recommendations=recs,
        ideal_targets={"target_cqs": 75, "recommended_word_count": 1600, "external_link_percentage": "30-60%", "minimum_sources": 6},
        llm_key_signals=overall_llm_signals,
        suggested_search_prompts=[
            "How to improve AI citation visibility",
            "GEO optimisation best practices 2025",
            "How to get cited by Perplexity and ChatGPT",
            "AI overview content optimisation guide",
            "What is Citation Quality Score",
            "How to appear in generative search answers",
        ],
    )


def _dict_to_enrichment(d: dict) -> GeminiEnrichment:
    return GeminiEnrichment(
        business_impact=d.get("business_impact", ""),
        quick_wins=d.get("quick_wins", []),
        recommendations=d.get("recommendations", []),
        ideal_targets=d.get("ideal_targets", {}),
        llm_key_signals=d.get("llm_key_signals", {}),
        suggested_search_prompts=d.get("suggested_search_prompts", []),
    )


# ──────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ──────────────────────────────────────────────────────────────────────────────

def enrich_report(
    result: AuditResult,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> AuditResult:
    """
    Enrich all PageResults with AI-generated content.
    Uses one batched Gemini call if API key provided; falls back to heuristics.
    Mutates result in-place. Returns result.
    """
    api_key = result.config.gemini_api_key.strip()
    n = len(result.pages)

    if not api_key:
        if progress_cb:
            progress_cb("No Gemini key — using heuristic enrichment...")
        for page in result.pages:
            page.enrichment = _heuristic_enrichment_for_page(page, result.pages.index(page) + 1)
        result.overall_enrichment = _heuristic_overall_enrichment(result)
        return result

    # Build prompt
    pages_data = _build_pages_data(result)
    max_tokens = min(600 + n * 1400, 8000)
    prompt = PROMPT_TEMPLATE.format(pages_data=json.dumps(pages_data, indent=2))

    if progress_cb:
        progress_cb(f"Calling Gemini AI for {n} page{'s' if n != 1 else ''}...")

    try:
        raw = _call_gemini(api_key, prompt, max_tokens)
        parsed = _parse_gemini_response(raw)
    except Exception as e:
        if progress_cb:
            progress_cb(f"Gemini call failed ({e}) — using heuristic fallback...")
        for page in result.pages:
            page.enrichment = _heuristic_enrichment_for_page(page, result.pages.index(page) + 1)
        result.overall_enrichment = _heuristic_overall_enrichment(result)
        return result

    # Map parsed results back to pages
    by_page_num = {item.get("page_number", 0): item for item in parsed}

    # Overall enrichment (page_number=0)
    if 0 in by_page_num:
        result.overall_enrichment = _dict_to_enrichment(by_page_num[0])
    else:
        result.overall_enrichment = _heuristic_overall_enrichment(result)

    for i, page in enumerate(result.pages):
        key = i + 1
        if key in by_page_num:
            page.enrichment = _dict_to_enrichment(by_page_num[key])
        else:
            page.enrichment = _heuristic_enrichment_for_page(page, key)

    if progress_cb:
        progress_cb("Gemini enrichment complete.")

    return result