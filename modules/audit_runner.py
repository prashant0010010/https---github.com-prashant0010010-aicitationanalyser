"""
audit_runner.py — Two-phase audit pipeline for AiGeoPacific.
Phase 1: Fetch + score all pages (heuristic, no API cost).
Phase 2: One Gemini batch call for entire report enrichment.
"""

from __future__ import annotations

from typing import Callable, Optional

from modules.models import (
    AuditConfig, AuditResult, PageResult, MetricScores, GeminiEnrichment
)
from modules.scorer import score_page, estimate_llm_probabilities
from modules.gemini_enrichment import enrich_report


def run_audit(
    config: AuditConfig,
    progress_cb: Optional[Callable[[int, int, str, str], None]] = None,
) -> AuditResult:
    """
    Full audit pipeline.

    progress_cb(i, total, url, phase) called at each step.
    phase is "scoring" or "gemini".
    """
    result = AuditResult(config=config)
    total  = len(config.pages)

    # ── PHASE 1: Score all pages ───────────────────────────────────────────
    for i, page_cfg in enumerate(config.pages):
        url = page_cfg.url

        def _score_cb(msg: str, _url=url, _i=i):
            if progress_cb:
                progress_cb(_i, total, _url, "scoring")

        scores, word_index, title, error = score_page(page_cfg, progress_cb=_score_cb)

        llm_estimates = estimate_llm_probabilities(scores, config.selected_llms)

        page_result = PageResult(
            config=page_cfg,
            scores=scores,
            word_index=word_index,
            llm_estimates=llm_estimates,
            enrichment=GeminiEnrichment(),
            fetch_error=error,
        )
        result.pages.append(page_result)

        if progress_cb:
            progress_cb(i + 1, total, url, "scoring")

    # ── PHASE 2: AI enrichment (one Gemini call or heuristic) ─────────────
    def _enrich_cb(msg: str):
        if progress_cb:
            progress_cb(total, total, "all pages", "gemini")

    enrich_report(result, progress_cb=_enrich_cb)

    return result