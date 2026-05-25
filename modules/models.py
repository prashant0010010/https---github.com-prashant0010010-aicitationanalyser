"""
models.py — Data models, constants, and design tokens for AiGeoPacific.
All dataclasses, enums, and shared constants live here.
No Streamlit imports. No heavy dependencies.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

# ──────────────────────────────────────────────────────────────────────────────
# DESIGN TOKENS
# ──────────────────────────────────────────────────────────────────────────────

DARK_BG     = "#0a0c10"
GOLD        = "#f5b800"
SCORE_GREEN = "#166534"
SCORE_AMBER = "#92400e"
SCORE_RED   = "#991b1b"

# Light versions for PDF text on colored backgrounds
SCORE_GREEN_LIGHT = "#dcfce7"
SCORE_AMBER_LIGHT = "#fef3c7"
SCORE_RED_LIGHT   = "#fee2e2"

# Progress bar track
BAR_EMPTY_BG = "#eeeeee"

# ──────────────────────────────────────────────────────────────────────────────
# GEO-16 METRIC DEFINITIONS
# ──────────────────────────────────────────────────────────────────────────────

METRIC_WEIGHTS: dict[str, float] = {
    "Citation Density":          0.09,
    "Link Ratio":                0.04,
    "Source Diversity":          0.07,
    "Authority Signal":          0.13,
    "Topical Relevance":         0.12,
    "Unsupported Claims":        0.09,
    "Citation Placement":        0.06,
    "GEO/AI Readiness":          0.09,
    "Structure Score":           0.06,
    "Content Freshness":         0.04,
    "Schema Signals":            0.06,
    "BLUF Score":                0.07,
    "Earned Media Signals":      0.05,
    "Content Depth":             0.07,
    "Readability":               0.04,
    "Metadata Freshness":        0.02,
}

METRIC_SHORT_NAMES: dict[str, str] = {
    "Citation Density":          "Cite Density",
    "Link Ratio":                "Link Ratio",
    "Source Diversity":          "Source Div.",
    "Authority Signal":          "Authority",
    "Topical Relevance":         "Topical Rel.",
    "Unsupported Claims":        "Unsupported",
    "Citation Placement":        "Cite Place.",
    "GEO/AI Readiness":          "GEO Ready",
    "Structure Score":           "Structure",
    "Content Freshness":         "Freshness",
    "Schema Signals":            "Schema",
    "BLUF Score":                "BLUF",
    "Earned Media Signals":      "Earned Media",
    "Content Depth":             "Depth",
    "Readability":               "Readability",
    "Metadata Freshness":        "Meta Fresh.",
}

METRIC_DESCRIPTIONS: dict[str, str] = {
    "Citation Density":
        "Number of citations per 1,000 words. AI systems trust content that backs "
        "claims with external references. Weight: 9%.",
    "Link Ratio":
        "Percentage of links pointing to external domains. Ideal range is 30-60% "
        "external to signal openness and credibility. Weight: 4%.",
    "Source Diversity":
        "Count of distinct external domains cited. More unique sources = richer "
        "evidence base for AI citation. Weight: 7%.",
    "Authority Signal":
        "Average domain authority of cited sources. High-DA .gov/.edu links "
        "dramatically lift AI citation probability. Weight: 13%.",
    "Topical Relevance":
        "How closely citations and keywords cluster around the page's core topic. "
        "Evaluated per-page against that page's own keyword set. Weight: 12%.",
    "Unsupported Claims":
        "Bold factual assertions made without citation. Each unsupported claim "
        "subtracts 11 points from this metric's raw score. Weight: 9%.",
    "Citation Placement":
        "Are citations distributed across intro, body, and conclusion? Front-loaded "
        "or back-loaded citations score lower. Weight: 6%.",
    "GEO/AI Readiness":
        "Presence of FAQ blocks, direct-answer patterns, definitions, and structured "
        "Q&A that AI systems preferentially extract from. Weight: 9%.",
    "Structure Score":
        "Heading hierarchy, numbered/bulleted lists, appropriate article length. "
        "Well-structured content is easier for AI to parse. Weight: 6%.",
    "Content Freshness":
        "References to the current year or recent events within the body text. "
        "AI systems favour up-to-date information. Weight: 4%.",
    "Schema Signals":
        "Presence of JSON-LD structured data, FAQ schema, Open Graph tags. "
        "Schema markup provides explicit signals for AI parsers. Weight: 6%.",
    "BLUF Score":
        "Bottom Line Up Front — does the core answer appear in the first 100 words? "
        "Perplexity and ChatGPT heavily favour BLUF patterns. Weight: 7%.",
    "Earned Media Signals":
        "Mentions of the page/brand on Reddit, Wikipedia, Quora, or similar "
        "community platforms. Organic mentions boost authority signals. Weight: 5%.",
    "Content Depth":
        "Coverage breadth of secondary and long-tail keywords relevant to the page "
        "topic. Thin content scores low; comprehensive content scores high. Weight: 7%.",
    "Readability":
        "Flesch Reading Ease approximation. Aim for 50-70 (standard to fairly easy). "
        "Overly complex writing reduces AI extractability. Weight: 4%.",
    "Metadata Freshness":
        "Published and last-modified dates present in HTML metadata. Signals "
        "recency to crawlers and AI systems. Weight: 2%.",
}

LLM_NAMES = [
    "Google AI Overview",
    "ChatGPT (GPT-4o)",
    "Perplexity AI",
    "Google Gemini",
    "Microsoft Copilot",
    "Claude (Anthropic)",
]

# Heuristic signal weights per LLM (used in citation probability estimation)
LLM_SIGNAL_WEIGHTS: dict[str, dict[str, float]] = {
    "Google AI Overview": {
        "Schema Signals": 0.25,
        "Metadata Freshness": 0.20,
        "GEO/AI Readiness": 0.20,
        "Authority Signal": 0.15,
        "Topical Relevance": 0.10,
        "BLUF Score": 0.10,
    },
    "ChatGPT (GPT-4o)": {
        "Authority Signal": 0.25,
        "Topical Relevance": 0.20,
        "Content Depth": 0.20,
        "BLUF Score": 0.15,
        "Citation Density": 0.10,
        "Source Diversity": 0.10,
    },
    "Perplexity AI": {
        "BLUF Score": 0.25,
        "Citation Density": 0.20,
        "Source Diversity": 0.20,
        "GEO/AI Readiness": 0.15,
        "Readability": 0.10,
        "Topical Relevance": 0.10,
    },
    "Google Gemini": {
        "Schema Signals": 0.20,
        "Authority Signal": 0.20,
        "Topical Relevance": 0.20,
        "Content Freshness": 0.15,
        "Structure Score": 0.15,
        "Content Depth": 0.10,
    },
    "Microsoft Copilot": {
        "Authority Signal": 0.25,
        "Citation Density": 0.20,
        "Source Diversity": 0.15,
        "Structure Score": 0.15,
        "BLUF Score": 0.15,
        "Readability": 0.10,
    },
    "Claude (Anthropic)": {
        "Content Depth": 0.25,
        "Topical Relevance": 0.20,
        "Readability": 0.20,
        "GEO/AI Readiness": 0.15,
        "Citation Placement": 0.10,
        "BLUF Score": 0.10,
    },
}

# ──────────────────────────────────────────────────────────────────────────────
# DATACLASSES
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class PageConfig:
    """Per-URL audit configuration. Each page is scored against its own keywords."""
    url: str
    primary_keywords: list[str] = field(default_factory=list)
    secondary_keywords: list[str] = field(default_factory=list)
    custom_prompt: str = ""
    content_type: str = "blog"       # blog | product | landing | docs | news
    auditor_notes: str = ""          # filled in UI before PDF export


@dataclass
class AuditConfig:
    """Report-level settings — holds all PageConfigs + user choices."""
    pages: list[PageConfig] = field(default_factory=list)
    selected_llms: list[str] = field(default_factory=lambda: list(LLM_NAMES))
    gemini_api_key: str = ""
    report_title: str = "AI Citation Analysis Report"
    client_name: str = ""
    executive_summary_notes: str = ""


@dataclass
class MetricScores:
    """16 individual metric scores (0-100 each) for a single page."""
    citation_density: float = 0.0
    link_ratio: float = 0.0
    source_diversity: float = 0.0
    authority_signal: float = 0.0
    topical_relevance: float = 0.0
    unsupported_claims: float = 0.0
    citation_placement: float = 0.0
    geo_ai_readiness: float = 0.0
    structure_score: float = 0.0
    content_freshness: float = 0.0
    schema_signals: float = 0.0
    bluf_score: float = 0.0
    earned_media_signals: float = 0.0
    content_depth: float = 0.0
    readability: float = 0.0
    metadata_freshness: float = 0.0

    @property
    def as_dict(self) -> dict[str, float]:
        return {
            "Citation Density":      self.citation_density,
            "Link Ratio":            self.link_ratio,
            "Source Diversity":      self.source_diversity,
            "Authority Signal":      self.authority_signal,
            "Topical Relevance":     self.topical_relevance,
            "Unsupported Claims":    self.unsupported_claims,
            "Citation Placement":    self.citation_placement,
            "GEO/AI Readiness":      self.geo_ai_readiness,
            "Structure Score":       self.structure_score,
            "Content Freshness":     self.content_freshness,
            "Schema Signals":        self.schema_signals,
            "BLUF Score":            self.bluf_score,
            "Earned Media Signals":  self.earned_media_signals,
            "Content Depth":         self.content_depth,
            "Readability":           self.readability,
            "Metadata Freshness":    self.metadata_freshness,
        }

    @property
    def cqs(self) -> float:
        """Weighted Citation Quality Score (0-100)."""
        scores = self.as_dict
        return round(
            sum(scores[m] * METRIC_WEIGHTS[m] for m in METRIC_WEIGHTS), 1
        )


@dataclass
class LLMCitationEstimate:
    """Heuristic citation probability for a single LLM model."""
    model: str
    probability: float          # 0-100
    top_signals: list[str]      # top 3 contributing metric names
    interpretation: str = ""    # one-sentence explanation (AI-generated or heuristic)


@dataclass
class WordIndexEntry:
    """Single word in the word index."""
    word: str
    count: int
    density: float              # occurrences per 1,000 words
    relevance: str              # "primary" | "secondary" | "general"


@dataclass
class GeminiEnrichment:
    """All AI-generated content for one page (or the overall executive summary)."""
    business_impact: str = ""
    quick_wins: list[str] = field(default_factory=list)
    recommendations: list[dict] = field(default_factory=list)   # [{priority, action}]
    ideal_targets: dict = field(default_factory=dict)
    llm_key_signals: dict[str, str] = field(default_factory=dict)
    suggested_search_prompts: list[str] = field(default_factory=list)


@dataclass
class PageResult:
    """Full audit result for a single page."""
    config: PageConfig
    scores: MetricScores
    word_index: list[WordIndexEntry] = field(default_factory=list)
    llm_estimates: list[LLMCitationEstimate] = field(default_factory=list)
    enrichment: GeminiEnrichment = field(default_factory=GeminiEnrichment)
    fetch_error: str = ""       # set if URL fetch failed

    @property
    def title(self) -> str:
        """Best-effort page title from URL."""
        from urllib.parse import urlparse
        parts = urlparse(self.config.url).path.strip("/").split("/")
        return parts[-1].replace("-", " ").replace("_", " ").title() if parts and parts[-1] else self.config.url


@dataclass
class AuditResult:
    """Complete audit result — one per report run."""
    config: AuditConfig
    pages: list[PageResult] = field(default_factory=list)
    overall_enrichment: GeminiEnrichment = field(default_factory=GeminiEnrichment)

    @property
    def avg_cqs(self) -> float:
        if not self.pages:
            return 0.0
        return round(sum(p.scores.cqs for p in self.pages) / len(self.pages), 1)

    @property
    def strong_pages(self) -> list[PageResult]:
        return [p for p in self.pages if p.scores.cqs >= 70]

    @property
    def weak_pages(self) -> list[PageResult]:
        return [p for p in self.pages if p.scores.cqs < 45]

    @property
    def moderate_pages(self) -> list[PageResult]:
        return [p for p in self.pages if 45 <= p.scores.cqs < 70]