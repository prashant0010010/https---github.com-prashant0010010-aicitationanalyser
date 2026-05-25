"""
scorer.py — GEO-16 metric scoring engine for AiGeoPacific.
Fetches page HTML and computes all 16 metric scores.
No Streamlit imports. Pure Python + BeautifulSoup + regex.
"""

from __future__ import annotations

import re
import math
import datetime
import collections
import urllib.request
import urllib.error
from typing import Callable, Optional
from urllib.parse import urlparse, urljoin

from modules.models import (
    PageConfig, MetricScores, WordIndexEntry, LLMCitationEstimate,
    LLM_SIGNAL_WEIGHTS, LLM_NAMES, METRIC_WEIGHTS
)

# ──────────────────────────────────────────────────────────────────────────────
# HTML FETCH
# ──────────────────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def fetch_html(url: str, timeout: int = 15) -> tuple[str, str]:
    """
    Fetch raw HTML and page title from URL.
    Returns (html, title). Raises on network error.
    """
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    # Extract title
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    title = title_match.group(1).strip() if title_match else url
    return html, title


def html_to_text(html: str) -> str:
    """Strip tags; collapse whitespace. No BeautifulSoup dependency."""
    text = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&[a-z]+;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _word_count(text: str) -> int:
    return len(text.split())


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?]+", text) if len(s.strip()) > 10]


def _external_links(html: str, base_url: str) -> tuple[int, int, set[str]]:
    """Returns (internal_count, external_count, external_domains)."""
    base_domain = urlparse(base_url).netloc.lower()
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, re.IGNORECASE)
    internal, external, ext_domains = 0, 0, set()
    for href in hrefs:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        try:
            domain = urlparse(href).netloc.lower()
        except Exception:
            continue
        if not domain:
            internal += 1
        elif domain == base_domain or domain.endswith("." + base_domain):
            internal += 1
        else:
            external += 1
            ext_domains.add(domain)
    return internal, external, ext_domains


def _citation_count(html: str) -> int:
    """Rough citation count — anchors that look like references."""
    # Count <a> tags pointing to external domains (not nav/footer-like)
    links = re.findall(r'<a\s[^>]*href=["\']https?://[^"\']+["\'][^>]*>', html, re.IGNORECASE)
    return len(links)


def _has_faq_block(html: str, text: str) -> bool:
    faq_patterns = [
        r'(?i)frequently asked questions',
        r'(?i)<div[^>]*faq',
        r'(?i)class=["\'][^"\']*faq[^"\']*["\']',
        r'(?i)\bQ:\s',
        r'(?i)\bQ\.\s',
    ]
    return any(re.search(p, html or text) for p in faq_patterns)


def _has_definitions(text: str) -> bool:
    return bool(re.search(r"(?i)(is defined as|refers to|means that|in other words|i\.e\.,)", text))


def _bluf_score(text: str, primary_keywords: list[str]) -> float:
    """Does the core topic appear in the first 100 words?"""
    first_100 = " ".join(text.split()[:100]).lower()
    if not primary_keywords:
        return 50.0
    hits = sum(1 for kw in primary_keywords if kw.lower() in first_100)
    return min(100.0, (hits / len(primary_keywords)) * 100)


def _readability(text: str) -> float:
    """Approximate Flesch Reading Ease."""
    sentences = _sentences(text)
    words = text.split()
    if not sentences or not words:
        return 50.0
    avg_sentence_len = len(words) / len(sentences)
    # Syllable count approximation
    syllables = sum(max(1, len(re.findall(r"[aeiouAEIOU]", w))) for w in words)
    avg_syllables = syllables / len(words)
    score = 206.835 - 1.015 * avg_sentence_len - 84.6 * avg_syllables
    return max(0.0, min(100.0, score))


def _schema_signals(html: str) -> float:
    score = 0.0
    if re.search(r'application/ld\+json', html, re.IGNORECASE):
        score += 40
    if re.search(r'"@type"\s*:\s*"FAQPage"', html, re.IGNORECASE):
        score += 30
    if re.search(r'og:title|og:description', html, re.IGNORECASE):
        score += 15
    if re.search(r'<meta[^>]*name=["\']description["\']', html, re.IGNORECASE):
        score += 15
    return min(100.0, score)


def _metadata_freshness(html: str) -> float:
    score = 0.0
    current_year = str(datetime.datetime.now().year)
    if re.search(r'datePublished|date_published|publishedDate', html, re.IGNORECASE):
        score += 50
    if re.search(r'dateModified|date_modified|modifiedDate|lastmod', html, re.IGNORECASE):
        score += 30
    if current_year in html:
        score += 20
    return min(100.0, score)


def _content_freshness(text: str) -> float:
    """References to current or recent years."""
    current_year = datetime.datetime.now().year
    years_found = re.findall(r'\b(20\d{2})\b', text)
    if not years_found:
        return 20.0
    recent = sum(1 for y in years_found if int(y) >= current_year - 1)
    score = min(100.0, 20 + recent * 15)
    return score


def _earned_media_signals(text: str, html: str) -> float:
    """Mentions of community platforms."""
    platforms = ["reddit", "wikipedia", "quora", "medium", "hackernews", "stack overflow", "github"]
    hits = sum(1 for p in platforms if p in text.lower() or p in html.lower())
    return min(100.0, hits * 20)


def _structure_score(html: str, text: str) -> float:
    score = 0.0
    # Headings
    h2 = len(re.findall(r'<h2[^>]*>', html, re.IGNORECASE))
    h3 = len(re.findall(r'<h3[^>]*>', html, re.IGNORECASE))
    if h2 >= 2:
        score += 30
    elif h2 == 1:
        score += 15
    if h3 >= 2:
        score += 20
    # Lists
    if re.search(r'<[uo]l[^>]*>', html, re.IGNORECASE):
        score += 20
    # Word count in acceptable range (600-4000)
    wc = _word_count(text)
    if 600 <= wc <= 4000:
        score += 20
    elif wc > 300:
        score += 10
    # Numbered lists / ordered
    if re.search(r'<ol[^>]*>', html, re.IGNORECASE):
        score += 10
    return min(100.0, score)


def _topical_relevance(text: str, primary_keywords: list[str], secondary_keywords: list[str]) -> float:
    """Per-page keyword relevance — only against this page's own keyword set."""
    if not primary_keywords:
        return 50.0
    text_lower = text.lower()
    words = text_lower.split()
    total_words = max(1, len(words))

    primary_score = 0.0
    for kw in primary_keywords:
        density = text_lower.count(kw.lower()) / total_words * 1000
        primary_score += min(25.0, density * 5)
    primary_score = min(60.0, primary_score)

    secondary_score = 0.0
    if secondary_keywords:
        for kw in secondary_keywords:
            if kw.lower() in text_lower:
                secondary_score += 8
        secondary_score = min(40.0, secondary_score)

    return min(100.0, primary_score + secondary_score)


def _content_depth(text: str, secondary_keywords: list[str]) -> float:
    if not secondary_keywords:
        wc = _word_count(text)
        return min(100.0, (wc / 2000) * 100)
    text_lower = text.lower()
    hits = sum(1 for kw in secondary_keywords if kw.lower() in text_lower)
    coverage = hits / len(secondary_keywords)
    return round(coverage * 100, 1)


def _unsupported_claims_score(text: str, citation_count: int) -> float:
    """Identify bold/strong assertions without nearby citations."""
    # Heuristic: sentences with superlatives / absolute claims
    claim_patterns = [
        r"(?i)\b(best|always|never|every|all|none|only|must|guaranteed|proven|unique)\b",
        r"(?i)\b(significantly|dramatically|massively|hugely|completely|totally)\b",
    ]
    claims = 0
    sentences = _sentences(text)
    for s in sentences:
        if any(re.search(p, s) for p in claim_patterns):
            claims += 1

    # Penalise if claims are high relative to citations
    ratio = citation_count / max(1, claims)
    if claims == 0:
        return 85.0
    if ratio >= 1:
        return 80.0
    # Each unsupported claim deducts 11 pts from 100
    unsupported = max(0, claims - citation_count)
    return max(0.0, 100 - unsupported * 11)


def _citation_placement(html: str) -> float:
    """Are citations spread across intro/body/conclusion?"""
    # Divide HTML into thirds; count link presence per third
    third = max(1, len(html) // 3)
    parts = [html[:third], html[third:2 * third], html[2 * third:]]
    has_links = [bool(re.search(r'<a\s[^>]*href=["\']https?://', p, re.IGNORECASE)) for p in parts]
    found = sum(has_links)
    return {0: 10.0, 1: 35.0, 2: 65.0, 3: 100.0}[found]


def _authority_signal(ext_domains: set[str]) -> float:
    """
    Heuristic authority score based on link targets.
    Real DA lookup would require an API — this is free-tier approximation.
    """
    if not ext_domains:
        return 0.0
    high_auth_tlds = {".gov", ".edu", ".org"}
    high_auth_domains = {
        "wikipedia.org", "ncbi.nlm.nih.gov", "scholar.google.com",
        "pubmed.ncbi.nlm.nih.gov", "who.int", "cdc.gov", "nature.com",
        "sciencedirect.com", "springer.com", "researchgate.net",
        "nytimes.com", "bbc.com", "reuters.com", "apnews.com",
        "ahrefs.com", "moz.com", "semrush.com",
    }
    score = 0.0
    per_domain = min(30.0, 100 / max(1, len(ext_domains)))
    for d in ext_domains:
        if any(d.endswith(tld) for tld in high_auth_tlds):
            score += per_domain * 1.5
        elif any(d == hd or d.endswith("." + hd) for hd in high_auth_domains):
            score += per_domain * 1.3
        else:
            score += per_domain
    return min(100.0, score)


# ──────────────────────────────────────────────────────────────────────────────
# WORD INDEX
# ──────────────────────────────────────────────────────────────────────────────

STOP_WORDS = set("""
a an the and or but in on at to for of with is are was were be been being
have has had do does did will would could should may might shall can not no
nor so yet both either neither as if when where while than then this that
these those it its we us our they them their i me my you your he him his
she her from by into out up about after before between through over under
within without along across behind below beneath beside beyond during except
since until upon through within without per via etc
""".split())


def build_word_index(text: str, primary_keywords: list[str], secondary_keywords: list[str]) -> list[WordIndexEntry]:
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    total = max(1, len(words))
    counts = collections.Counter(words)

    # Remove stop words
    for sw in STOP_WORDS:
        counts.pop(sw, None)

    primary_set = {kw.lower() for kw in primary_keywords}
    secondary_set = {kw.lower() for kw in secondary_keywords}

    entries = []
    for word, count in counts.most_common(30):
        density = round(count / total * 1000, 2)
        if word in primary_set or any(word in kw for kw in primary_set):
            relevance = "primary"
        elif word in secondary_set or any(word in kw for kw in secondary_set):
            relevance = "secondary"
        else:
            relevance = "general"
        entries.append(WordIndexEntry(word=word, count=count, density=density, relevance=relevance))
    return entries


# ──────────────────────────────────────────────────────────────────────────────
# LLM CITATION PROBABILITY ESTIMATION
# ──────────────────────────────────────────────────────────────────────────────

def estimate_llm_probabilities(
    scores: MetricScores,
    selected_llms: list[str]
) -> list[LLMCitationEstimate]:
    metric_scores = scores.as_dict
    results = []
    for llm in selected_llms:
        weights = LLM_SIGNAL_WEIGHTS.get(llm, {})
        prob = sum(metric_scores.get(m, 0) * w for m, w in weights.items())
        prob = round(min(100.0, max(0.0, prob)), 1)

        # Top contributing signals
        contributions = {m: metric_scores.get(m, 0) * w for m, w in weights.items()}
        top_signals = sorted(contributions, key=contributions.get, reverse=True)[:3]

        results.append(LLMCitationEstimate(
            model=llm,
            probability=prob,
            top_signals=top_signals,
        ))
    return results


# ──────────────────────────────────────────────────────────────────────────────
# MAIN SCORE FUNCTION
# ──────────────────────────────────────────────────────────────────────────────

def score_page(
    config: PageConfig,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> tuple[MetricScores, list[WordIndexEntry], str, str]:
    """
    Fetch and score one page. Returns (scores, word_index, title, error).
    error is empty string on success.
    """
    if progress_cb:
        progress_cb(f"Fetching {config.url}...")

    try:
        html, title = fetch_html(config.url)
    except Exception as e:
        empty = MetricScores()
        return empty, [], config.url, str(e)

    text = html_to_text(html)

    if progress_cb:
        progress_cb(f"Scoring {title[:40]}...")

    wc = _word_count(text)
    citations = _citation_count(html)
    internal_links, external_links, ext_domains = _external_links(html, config.url)
    total_links = internal_links + external_links

    # 1. Citation Density
    citation_density = min(100.0, (citations / max(1, wc)) * 1000 * 10)

    # 2. Link Ratio (30-60% external is ideal)
    if total_links == 0:
        link_ratio = 0.0
    else:
        ext_pct = external_links / total_links * 100
        if 30 <= ext_pct <= 60:
            link_ratio = 100.0
        elif ext_pct < 30:
            link_ratio = (ext_pct / 30) * 100
        else:
            link_ratio = max(0.0, 100 - (ext_pct - 60) * 2)

    # 3. Source Diversity
    source_diversity = min(100.0, len(ext_domains) * 10)

    # 4. Authority Signal
    authority_signal = _authority_signal(ext_domains)

    # 5. Topical Relevance (per-page keywords only)
    topical_relevance = _topical_relevance(text, config.primary_keywords, config.secondary_keywords)

    # 6. Unsupported Claims
    unsupported_claims = _unsupported_claims_score(text, citations)

    # 7. Citation Placement
    citation_placement = _citation_placement(html)

    # 8. GEO/AI Readiness
    faq = _has_faq_block(html, text)
    defs = _has_definitions(text)
    geo_base = 20.0
    if faq:
        geo_base += 40
    if defs:
        geo_base += 25
    if re.search(r"(?i)(in conclusion|to summarize|key takeaway|in summary)", text):
        geo_base += 15
    geo_ai_readiness = min(100.0, geo_base)

    # 9. Structure Score
    structure_score = _structure_score(html, text)

    # 10. Content Freshness
    content_freshness = _content_freshness(text)

    # 11. Schema Signals
    schema_signals = _schema_signals(html)

    # 12. BLUF Score
    bluf_score = _bluf_score(text, config.primary_keywords)

    # 13. Earned Media Signals
    earned_media = _earned_media_signals(text, html)

    # 14. Content Depth
    content_depth = _content_depth(text, config.secondary_keywords)

    # 15. Readability
    readability = _readability(text)

    # 16. Metadata Freshness
    metadata_freshness = _metadata_freshness(html)

    scores = MetricScores(
        citation_density=round(citation_density, 1),
        link_ratio=round(link_ratio, 1),
        source_diversity=round(source_diversity, 1),
        authority_signal=round(authority_signal, 1),
        topical_relevance=round(topical_relevance, 1),
        unsupported_claims=round(unsupported_claims, 1),
        citation_placement=round(citation_placement, 1),
        geo_ai_readiness=round(geo_ai_readiness, 1),
        structure_score=round(structure_score, 1),
        content_freshness=round(content_freshness, 1),
        schema_signals=round(schema_signals, 1),
        bluf_score=round(bluf_score, 1),
        earned_media_signals=round(earned_media, 1),
        content_depth=round(content_depth, 1),
        readability=round(readability, 1),
        metadata_freshness=round(metadata_freshness, 1),
    )

    word_index = build_word_index(text, config.primary_keywords, config.secondary_keywords)

    return scores, word_index, title, ""