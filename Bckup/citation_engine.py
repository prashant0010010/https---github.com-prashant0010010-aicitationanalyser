"""
citation_engine.py v3 — AiGeoPacific
Fixes applied:
  1. Report title -> "AI Citation Analysis Report"
  2. All PDF charts use white backgrounds (print-friendly)
  3. Score breakdown table: full metric names, vertical-friendly layout
  4. detail_notes field added to PageResult (per-page auditor notes)
  5. Gemini AI single batch call per page -> prompts + recommendations + LLM signals
  6. LLM signals are Gemini-generated and page-specific
  7. Word index shown as horizontal bar chart in PDF
  8. Appendix expanded: CQS formula, word index method, LLM simulation, all metrics
"""
from __future__ import annotations
import re, io, datetime, collections, json
from dataclasses import dataclass, field
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


# ─────────────────────────────────────────────────────────────────────────────
#  DATA MODELS
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class PageConfig:
    url:                str
    primary_keywords:   list[str] = field(default_factory=list)
    secondary_keywords: list[str] = field(default_factory=list)
    custom_prompt:      str       = ""
    content_type:       str       = "blog"

    @property
    def all_keywords(self): return self.primary_keywords + self.secondary_keywords
    @property
    def all_keyword_words(self):
        w = set()
        for kw in self.all_keywords: w.update(kw.lower().split())
        return w
    @property
    def primary_words(self):
        w = set()
        for kw in self.primary_keywords: w.update(kw.lower().split())
        return w


@dataclass
class AuditConfig:
    pages:         list[PageConfig]
    selected_llms: list[str] = field(default_factory=lambda: list(ALL_LLM_MODELS))
    client_name:   str  = ""
    preparer:      str  = ""
    brand_name:    str  = "AiGeoPacific"
    package:       str  = "Standard"
    inc_recs:      bool = True
    inc_table:     bool = True
    inc_appendix:  bool = True
    gemini_api_key: str = ""

    @property
    def url_list(self): return [p.url for p in self.pages]


ALL_LLM_MODELS = [
    "Google AI Overview",
    "ChatGPT (GPT-4o)",
    "Perplexity AI",
    "Google Gemini",
    "Microsoft Copilot",
    "Claude (Anthropic)",
]


@dataclass
class LLMCitationEstimate:
    model:       str
    probability: int
    signal:      str   # now Gemini-generated when API key available


@dataclass
class WordIndexEntry:
    word:      str
    count:     int
    density:   float
    relevance: str   # "Primary" | "Secondary" | "General"


@dataclass
class MetricScores:
    citation_density:   int = 0
    link_ratio:         int = 0
    source_diversity:   int = 0
    authority:          int = 0
    topical_relevance:  int = 0
    unsupported_claims: int = 0
    placement:          int = 0
    geo_readiness:      int = 0
    structure:          int = 0
    freshness:          int = 0
    schema_signals:     int = 0
    bluf_score:         int = 0
    earned_media:       int = 0
    content_depth:      int = 0
    readability:        int = 0
    meta_freshness:     int = 0

    @property
    def cqs(self) -> int:
        W = {
            "citation_density": .09, "link_ratio": .04, "source_diversity": .07,
            "authority": .13, "topical_relevance": .12, "unsupported_claims": .09,
            "placement": .06, "geo_readiness": .09, "structure": .06,
            "freshness": .04, "schema_signals": .06, "bluf_score": .07,
            "earned_media": .05, "content_depth": .07, "readability": .04,
            "meta_freshness": .02,
        }
        return int(sum(W[k] * getattr(self, k) for k in W))

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


@dataclass
class PageResult:
    url:              str
    title:            str
    text:             str
    word_count:       int
    scores:           MetricScores
    recommendations:  list[str]
    link_ratio_label: str
    ext_domains:      list[str]
    n_ext:            int
    n_int:            int
    n_cite_patterns:  int
    unsupported_count: int
    fetch_error:      bool                      = False
    topic_hits:       dict[str, int]            = field(default_factory=dict)
    llm_estimates:    list[LLMCitationEstimate] = field(default_factory=list)
    word_index:       list[WordIndexEntry]      = field(default_factory=list)
    page_cfg:         PageConfig                = field(default_factory=lambda: PageConfig(url=""))
    auto_prompts:     list[str]                 = field(default_factory=list)
    detail_notes:     str                       = ""   # auditor-written per-page notes

    @property
    def cqs(self): return self.scores.cqs
    @property
    def tier(self): return "strong" if self.cqs >= 70 else ("moderate" if self.cqs >= 45 else "weak")
    @property
    def tier_label(self): return "Strong" if self.cqs >= 70 else ("Moderate" if self.cqs >= 45 else "Needs Work")
    @property
    def tier_emoji(self): return "🟢" if self.cqs >= 70 else ("🟡" if self.cqs >= 45 else "🔴")


# ─────────────────────────────────────────────────────────────────────────────
#  AUTHORITY LOOKUP
# ─────────────────────────────────────────────────────────────────────────────

AUTHORITY_DOMAINS = {
    "who.int": 92, "nih.gov": 92, "cdc.gov": 90, "europa.eu": 88,
    "nature.com": 90, "sciencedirect.com": 87, "pubmed.ncbi.nlm.nih.gov": 90,
    "reuters.com": 84, "apnews.com": 84, "bbc.com": 82, "nytimes.com": 82,
    "theguardian.com": 80, "wsj.com": 82, "bloomberg.com": 82, "forbes.com": 72,
    "harvard.edu": 94, "mit.edu": 94, "stanford.edu": 94, "wikipedia.org": 68,
    "moz.com": 76, "searchengineland.com": 75, "semrush.com": 76, "ahrefs.com": 78,
    "searchenginejournal.com": 74, "backlinko.com": 76, "hubspot.com": 74,
    "reddit.com": 70, "quora.com": 65, "medium.com": 62,
    "github.com": 80, "stackoverflow.com": 78,
}
EARNED_MEDIA_DOMAINS = {"reddit.com","quora.com","wikipedia.org","medium.com",
                         "producthunt.com","news.ycombinator.com"}
STOP_WORDS = {
    "the","a","an","and","or","but","in","on","at","to","for","of","with","by",
    "from","up","about","into","through","is","are","was","were","be","been",
    "being","have","has","had","do","does","did","will","would","could","should",
    "may","might","can","that","this","these","those","it","its","he","she","they",
    "we","i","you","your","our","my","his","her","their","as","if","not","no",
    "so","than","then","when","where","which","who","how","what","why","more","also",
    "just","get","use","used","using","all","any","each","many","some","new",
    "one","two","three","need","help","want","make","page","site","web","www",
}

def _da(domain: str) -> int:
    domain = domain.lower().lstrip("www.")
    for k, v in AUTHORITY_DOMAINS.items():
        if k in domain: return v
    if domain.split(".")[-1] in ("gov","edu","mil","int"): return 92
    return 42


# ─────────────────────────────────────────────────────────────────────────────
#  GEMINI AI BATCH ENRICHMENT — single call per page, free quota
# ─────────────────────────────────────────────────────────────────────────────

def gemini_enrich_page(title: str, url: str, text_snippet: str,
                        page_cfg: PageConfig, scores: MetricScores,
                        selected_llms: list[str], api_key: str) -> dict:
    """
    Single Gemini API call per page that returns:
      - search_prompts: list[str] (6 realistic queries this page should answer)
      - recommendations: list[str] (5-8 page-specific actionable recommendations)
      - llm_signals: dict[model -> signal_str] (page-specific signal explanation per LLM)

    Falls back to heuristic values if API unavailable or quota exceeded.
    """
    if not api_key:
        return {}

    pk_str  = ", ".join(page_cfg.primary_keywords[:3])
    sk_str  = ", ".join(page_cfg.secondary_keywords[:4])
    prompt_ctx = page_cfg.custom_prompt or f"How to improve {pk_str}?"
    cqs     = scores.cqs
    weak_metrics = [k for k, v in scores.as_dict().items() if v < 50][:5]
    snippet = text_snippet[:800].replace("\n", " ")
    llm_list = ", ".join(selected_llms)

    system_prompt = """You are an expert SEO and GEO (Generative Engine Optimization) analyst.
Return ONLY valid JSON. No markdown, no preamble, no explanation outside the JSON object."""

    user_prompt = f"""Analyze this web page for AI citation readiness and return a JSON object.

Page: {title}
URL: {url}
Primary Keywords: {pk_str}
Secondary Keywords: {sk_str}
Custom Prompt: {prompt_ctx}
Content Snippet: {snippet}
Citation Quality Score: {cqs}/100
Weakest Metrics: {', '.join(weak_metrics)}
LLMs to assess: {llm_list}

Return this exact JSON structure (no extra fields):
{{
  "search_prompts": [
    "realistic search query 1 this page should answer",
    "realistic search query 2",
    "realistic search query 3",
    "realistic search query 4",
    "realistic search query 5",
    "realistic search query 6"
  ],
  "recommendations": [
    "Specific actionable recommendation 1 for this exact page and its keywords",
    "Specific actionable recommendation 2",
    "Specific actionable recommendation 3",
    "Specific actionable recommendation 4",
    "Specific actionable recommendation 5"
  ],
  "llm_signals": {{
    "Google AI Overview": "1-2 sentence explanation of why this specific page would or would not be cited by Google AI Overview, referencing its actual content and scores",
    "ChatGPT (GPT-4o)": "page-specific signal explanation for ChatGPT",
    "Perplexity AI": "page-specific signal explanation for Perplexity",
    "Google Gemini": "page-specific signal explanation for Gemini",
    "Microsoft Copilot": "page-specific signal explanation for Copilot",
    "Claude (Anthropic)": "page-specific signal explanation for Claude"
  }}
}}"""

    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}",
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": user_prompt}]}],
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1200},
            },
            timeout=20,
        )
        resp.raise_for_status()
        raw = resp.json()
        text = raw["candidates"][0]["content"]["parts"][0]["text"].strip()
        # Strip markdown fences if present
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        return json.loads(text)
    except Exception:
        return {}


# ─────────────────────────────────────────────────────────────────────────────
#  HEURISTIC FALLBACKS (used when Gemini unavailable)
# ─────────────────────────────────────────────────────────────────────────────

def _heuristic_prompts(title: str, page_cfg: PageConfig) -> list[str]:
    prompts, seen = [], set()
    for kw in page_cfg.primary_keywords[:2]:
        for tmpl in [f"What is {kw}?", f"How to improve {kw}", f"Best practices for {kw}"]:
            if tmpl.lower() not in seen:
                seen.add(tmpl.lower()); prompts.append(tmpl)
    for kw in page_cfg.secondary_keywords[:2]:
        for tmpl in [f"How does {kw} affect SEO?", f"What is {kw}?"]:
            if tmpl.lower() not in seen:
                seen.add(tmpl.lower()); prompts.append(tmpl)
    if page_cfg.custom_prompt and page_cfg.custom_prompt.lower() not in seen:
        prompts.insert(0, page_cfg.custom_prompt)
    return prompts[:6]


def _heuristic_llm_signals(scores: MetricScores, selected_llms: list[str]) -> dict[str, str]:
    cqs = scores.cqs
    return {
        "Google AI Overview": f"CQS {cqs}/100. Schema score {scores.schema_signals}/100 and freshness {scores.freshness}/100 are the primary signals for AIO citation. {'Schema markup should be added.' if scores.schema_signals < 50 else 'Schema signals are adequate.'}",
        "ChatGPT (GPT-4o)": f"CQS {cqs}/100. Authority score {scores.authority}/100 and earned media {scores.earned_media}/100 drive ChatGPT citation probability. {'Upgrade external citation sources.' if scores.authority < 50 else 'Authority signals are adequate.'}",
        "Perplexity AI": f"CQS {cqs}/100. BLUF score {scores.bluf_score}/100 and citation density {scores.citation_density}/100 are critical for Perplexity. {'Move core answer to first paragraph.' if scores.bluf_score < 50 else 'Answer placement is strong.'}",
        "Google Gemini": f"CQS {cqs}/100. Structure {scores.structure}/100 and readability {scores.readability}/100 are weighted for Gemini. {'Improve heading hierarchy and sentence clarity.' if scores.structure < 60 else 'Structure signals are adequate.'}",
        "Microsoft Copilot": f"CQS {cqs}/100. Authority {scores.authority}/100 and schema {scores.schema_signals}/100 are key for Copilot. {'Add structured data and authoritative citations.' if scores.schema_signals < 50 else 'Structured signals are adequate.'}",
        "Claude (Anthropic)": f"CQS {cqs}/100. Readability {scores.readability}/100 and unsupported claims {scores.unsupported_claims}/100 are primary signals for Claude. {'Add citations for all bold assertions.' if scores.unsupported_claims < 60 else 'Claim-backing is adequate.'}",
    }


# ─────────────────────────────────────────────────────────────────────────────
#  LLM CITATION PROBABILITY (heuristic — no API)
# ─────────────────────────────────────────────────────────────────────────────

def estimate_llm_citations(scores: MetricScores, selected_llms: list[str],
                            ai_signals: dict | None = None) -> list[LLMCitationEstimate]:
    model_weights = {
        "Google AI Overview": scores.schema_signals*.22 + scores.freshness*.18 + scores.structure*.15 + scores.bluf_score*.15 + scores.authority*.15 + scores.meta_freshness*.15,
        "ChatGPT (GPT-4o)":   scores.authority*.25 + scores.earned_media*.20 + scores.citation_density*.20 + scores.content_depth*.20 + scores.source_diversity*.15,
        "Perplexity AI":       scores.bluf_score*.25 + scores.citation_density*.22 + scores.placement*.20 + scores.topical_relevance*.18 + scores.geo_readiness*.15,
        "Google Gemini":       scores.schema_signals*.18 + scores.structure*.20 + scores.readability*.18 + scores.geo_readiness*.18 + scores.authority*.14 + scores.freshness*.12,
        "Microsoft Copilot":  scores.authority*.22 + scores.schema_signals*.20 + scores.structure*.18 + scores.earned_media*.20 + scores.citation_density*.20,
        "Claude (Anthropic)": scores.readability*.22 + scores.unsupported_claims*.22 + scores.content_depth*.20 + scores.topical_relevance*.18 + scores.placement*.18,
    }
    fallback_signals = _heuristic_llm_signals(scores, selected_llms)
    results = []
    for model in selected_llms:
        if model not in model_weights: continue
        prob   = int(min(max(model_weights[model] * .85, 5), 95))
        signal = (ai_signals or {}).get(model) or fallback_signals.get(model, "")
        results.append(LLMCitationEstimate(model=model, probability=prob, signal=signal))
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  WORD INDEX
# ─────────────────────────────────────────────────────────────────────────────

def build_word_index(text: str, page_cfg: PageConfig, top_n: int = 30) -> list[WordIndexEntry]:
    words   = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    total   = max(len(words), 1)
    counter = collections.Counter(w for w in words if w not in STOP_WORDS)
    pw      = page_cfg.primary_words
    sw: set = set()
    for kw in page_cfg.secondary_keywords: sw.update(kw.lower().split())
    result  = []
    for word, count in counter.most_common(top_n):
        rel = "Primary" if word in pw else ("Secondary" if word in sw else "General")
        result.append(WordIndexEntry(word=word, count=count,
                                      density=round(count/total*100, 2), relevance=rel))
    return result


# ─────────────────────────────────────────────────────────────────────────────
#  FETCHER
# ─────────────────────────────────────────────────────────────────────────────

def fetch_page(url: str):
    hdrs = {"User-Agent": "Mozilla/5.0 (compatible; AiGeoPacific-Audit/4.0)",
            "Accept-Language": "en-US,en;q=0.9"}
    try:
        r = requests.get(url.strip(), headers=hdrs, timeout=14)
        r.raise_for_status()
        raw  = r.text
        soup = BeautifulSoup(raw, "html.parser")
        title = (soup.title.string or url).strip()[:120]
        links = [a.get("href","") for a in soup.find_all("a", href=True)]
        for t in soup(["script","style","nav","footer","header","aside","iframe"]):
            t.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        return title, text[:12000], links, raw
    except Exception as e:
        return url, f"FETCH_ERROR:{e}", [], ""


# ─────────────────────────────────────────────────────────────────────────────
#  SCORING ENGINE
# ─────────────────────────────────────────────────────────────────────────────

def score_page(url, title, text, links, raw_html, page_cfg: PageConfig,
               selected_llms: list[str], gemini_key: str = "") -> PageResult:

    words    = re.findall(r'\b\w+\b', text.lower())
    wc       = max(len(words), 1)
    sents    = re.split(r'(?<=[.!?])\s+', text.strip())
    n_sents  = max(len(sents), 1)
    parsed   = urlparse(url.rstrip("/"))
    own_host = parsed.netloc.lower()
    year_now = datetime.datetime.now().year
    tl       = text.lower()

    all_kw_words = page_cfg.all_keyword_words
    primary_w    = page_cfg.primary_words
    all_topics   = page_cfg.primary_keywords + page_cfg.secondary_keywords
    topic_hits   = {kw: sum(1 for w in words if w in set(kw.lower().split())) for kw in all_topics}

    ext_links = [l for l in links if l.startswith("http") and own_host not in l]
    int_links = [l for l in links if not l.startswith("http") or own_host in l]
    n_ext, n_int = len(ext_links), len(int_links)
    ext_domains: set[str] = set()
    for l in ext_links:
        try: ext_domains.add(urlparse(l).netloc.lower().lstrip("www."))
        except: pass

    # 1 Citation Density
    cp = re.findall(r'(according to|cited by|source:|references?|as noted in|study found|research shows|\[\d+\]|\(\d{4}\)|doi:|et al\.|data from|report by|survey)', tl)
    cit_dens = min(int(((len(cp)+n_ext)/wc)*1000*11), 100)

    # 2 Link Ratio
    ext_r = n_ext / max(n_ext+n_int, 1)
    lr = 88 if .3<=ext_r<=.6 else (62 if .15<=ext_r<.3 else (60 if .6<ext_r<=.8 else 32))
    lrl = f"{n_ext} ext / {n_int} int"

    # 3 Source Diversity
    src_div = min(len(ext_domains)*13, 100)

    # 4 Authority
    auth = int(sum(_da(d) for d in ext_domains)/len(ext_domains)) if ext_domains else min(sum(8 for kw in ["research","study","journal","university","government","data","institute"] if kw in tl), 48)

    # 5 Topical Relevance
    top_score = 0
    for m in re.finditer(r'(according to|source:|research shows|cited|et al\.|\[\d+\]|\(\d{4}\)|data from)', tl):
        s, e = max(0,m.start()-80), min(len(text),m.end()+80)
        top_score += sum(1 for w in all_kw_words if w in text[s:e].lower()) * 12
    top_score = min(top_score, 100) if all_kw_words else 50
    type_sig = {"faq":r'\b(faq|q:|a:)\b',"product":r'\b(price|buy|feature)\b',"news":r'\b(breaking|announced|published)\b',"blog":r'\b(introduction|conclusion)\b',"landing":r'\b(sign up|free trial)\b'}
    if page_cfg.content_type in type_sig and re.search(type_sig[page_cfg.content_type], tl):
        top_score = min(top_score+12, 100)
    if page_cfg.custom_prompt:
        pw2 = set(page_cfg.custom_prompt.lower().split()) - STOP_WORDS
        top_score = min(top_score + min(sum(1 for w in pw2 if w in tl)*4, 16), 100)

    # 6 Unsupported Claims
    cr = re.compile(r'\b(always|never|proven|definitely|certainly|all|every|most|best|worst|guarantee|undeniable|clearly|obviously|leading|unique|revolutionary|unprecedented|groundbreaking)\b', re.I)
    cs = [s for s in sents if cr.search(s)]
    backed = sum(1 for x in cs if re.search(r'(source|study|according|data|research|\[\d+\]|\(\d{4}\)|report)',x,re.I))
    unsup_count = max(len(cs)-backed, 0)
    unsup_score = max(0, 100-unsup_count*11)

    # 7 Placement
    cr2 = r'(according to|research shows|cited|source:|data from|\[\d+\])'
    pl = 35
    if re.search(cr2, text[:int(len(text)*.25)].lower()):   pl += 28
    if re.search(cr2, text[int(len(text)*.25):int(len(text)*.75)].lower()): pl += 22
    if re.search(cr2, text[int(len(text)*.75):].lower()):   pl += 15
    pl = min(pl, 100)

    # 8 GEO
    geo = 0
    if re.search(r'\b(is|are|means|defined as|refers to|essentially)\b', tl): geo += 16
    if re.search(r'\b(best|top|key|primary|main|core)\b', tl):                geo += 10
    if re.search(r'(what is|how does|why does|when should|which is)', tl):    geo += 18
    if re.search(r'\b(faq|question|answer|q:|a:|how to)\b', tl):              geo += 20
    if 300 < wc < 4000:                                                        geo += 16
    if re.search(r'(step \d|first,|second,|finally,|in conclusion)', tl):     geo += 10
    if re.search(r'\b\d+%|\b\d+ (percent|times)\b', tl):                      geo += 10
    geo_sc = min(geo, 100)

    # 9 Structure
    st = 0
    if re.search(r'\b(introduction|overview|summary|conclusion|key takeaway|tl;dr)\b', tl): st += 18
    if wc > 600:   st += 16
    if wc > 1200:  st += 12
    if wc > 2000:  st += 8
    if re.search(r'\b\d+\b', text): st += 8
    if re.search(r'(how to|step \d)', tl): st += 18
    if n_sents > 12: st += 10
    if '<h' in raw_html.lower()[:800]: st += 10
    struct_sc = min(st, 100)

    # 10 Freshness
    fresh = 88 if str(year_now) in text else (70 if str(year_now-1) in text else (50 if str(year_now-2) in text else 28))

    # 11 Schema
    rl = raw_html.lower()
    sch = 0
    if 'application/ld+json' in rl: sch += 35
    if '"@type"' in rl:              sch += 20
    if 'faqpage' in rl or 'howto' in rl: sch += 20
    if 'og:title' in rl or 'og:description' in rl: sch += 12
    if 'article:published_time' in rl: sch += 8
    if 'breadcrumb' in rl: sch += 5
    schema_sc = min(sch, 100)

    # 12 BLUF
    f100 = " ".join(words[:100])
    bluf = min(sum(1 for w in primary_w if w in f100)*12, 50)
    if re.search(r'(is|are|means|defined as|refers to)', f100): bluf += 25
    if re.search(r'\b(key|main|primary|most important)\b', f100): bluf += 15
    if wc > 100: bluf += 10
    bluf_sc = min(bluf, 100)

    # 13 Earned Media
    em = 0
    for d in ext_domains:
        if any(x in d for x in EARNED_MEDIA_DOMAINS): em += 18
    if re.search(r'\b(reddit|quora|wikipedia|hackernews|press release|featured in|as seen in|mentioned by|award|recognized|reviewed by|media coverage)\b', tl): em += 20
    em_sc = min(em, 100)

    # 14 Content Depth
    if page_cfg.secondary_keywords:
        covered = sum(1 for kw in page_cfg.secondary_keywords if topic_hits.get(kw,0) >= 2)
        dep = int(covered/len(page_cfg.secondary_keywords)*80) + (20 if wc > 1500 else 0)
    else:
        dep = min(sum(topic_hits.get(kw,0) for kw in page_cfg.primary_keywords)*4 + (20 if wc>1200 else 0), 100)
    dep_sc = min(dep, 100)

    # 15 Readability
    aws = wc/n_sents; acw = sum(len(w) for w in words)/wc
    fe  = max(0, min(100, 206.835-(1.015*aws)-(84.6*acw/5)))
    read_sc = 88 if 55<=fe<=80 else (65 if 40<=fe<55 else (70 if fe>=80 else 40))

    # 16 Meta Freshness
    mf = 0
    if 'published' in rl or 'date' in rl: mf += 30
    if str(year_now) in raw_html[:3000]:  mf += 40
    if 'last updated' in tl: mf += 20
    if 'updated' in rl[:2000]: mf += 10
    meta_sc = min(mf, 100)

    ms = MetricScores(
        citation_density=cit_dens, link_ratio=lr, source_diversity=src_div,
        authority=auth, topical_relevance=top_score, unsupported_claims=unsup_score,
        placement=pl, geo_readiness=geo_sc, structure=struct_sc, freshness=fresh,
        schema_signals=schema_sc, bluf_score=bluf_sc, earned_media=em_sc,
        content_depth=dep_sc, readability=read_sc, meta_freshness=meta_sc,
    )

    # ── Single Gemini batch call (if key available) ──────────────────────────
    ai_data   = {}
    text_snip = text[:800]
    if gemini_key:
        ai_data = gemini_enrich_page(title, url, text_snip, page_cfg, ms, selected_llms, gemini_key)

    # Prompts
    auto_prompts = ai_data.get("search_prompts") or _heuristic_prompts(title, page_cfg)

    # Recommendations — use AI if available, else heuristic
    ai_recs = ai_data.get("recommendations") or []
    if not ai_recs:
        pk_str = ", ".join(page_cfg.primary_keywords[:2]) or "your target topic"
        recs: list[str] = []
        if cit_dens  < 40: recs.append("Add inline citations — reference studies, data, or expert quotes. Aim for at least 8 citations per 1,000 words.")
        if lr        < 55: recs.append(f"Rebalance links ({lrl}). Aim for 30 to 60 percent external links to signal open research.")
        if src_div   < 45: recs.append("Diversify citation sources — link to more distinct domains instead of repeating the same site.")
        if auth      < 50: recs.append("Upgrade cited sources to .gov, .edu, or top-tier publications to boost trust signals.")
        if top_score < 45: recs.append(f"Citations are not near topic-relevant content ({pk_str}). Embed references within sentences about your target keywords.")
        if unsup_score < 60: recs.append(f"{unsup_count} bold claims without evidence. Every strong assertion needs a verifiable citation.")
        if pl        < 55: recs.append("Distribute citations across introduction, body, and conclusion rather than one section.")
        if geo_sc    < 50: recs.append("Add direct-answer passages, FAQ sections, and definitions to improve GEO readiness.")
        if schema_sc < 40: recs.append("No structured data detected. Add JSON-LD schema (FAQ, Article, HowTo) for machine-readable content.")
        if bluf_sc   < 45: recs.append(f"Core answer about {pk_str} is missing from the first 100 words. Move it to the opening paragraph.")
        if em_sc     < 30: recs.append("No earned media signals. Pursue mentions on Reddit, Quora, Wikipedia, or third-party publications.")
        if dep_sc < 50 and page_cfg.secondary_keywords:
            missing = [kw for kw in page_cfg.secondary_keywords if topic_hits.get(kw,0) < 2]
            if missing: recs.append(f"Thin coverage of: {', '.join(missing[:3])}. Add dedicated content sections for each.")
        if fresh     < 55: recs.append(f"Content appears dated. Update with {year_now} references or a Last Updated timestamp.")
        if read_sc   < 60: recs.append("Content may be too complex. Aim for Flesch Reading Ease 60 to 75.")
        if not recs:        recs.append("Page performs well across all 16 metrics. Minor freshness and earned media updates recommended.")
    else:
        recs = ai_recs

    # LLM estimates with AI signals
    ai_signals = ai_data.get("llm_signals") or {}
    llm_estimates = estimate_llm_citations(ms, selected_llms, ai_signals)

    return PageResult(
        url=url, title=title, text=text, word_count=wc,
        scores=ms, recommendations=recs, link_ratio_label=lrl,
        ext_domains=list(ext_domains)[:10], n_ext=n_ext, n_int=n_int,
        n_cite_patterns=len(cp), unsupported_count=unsup_count,
        fetch_error=text.startswith("FETCH_ERROR"),
        topic_hits=topic_hits, llm_estimates=llm_estimates,
        word_index=build_word_index(text, page_cfg),
        page_cfg=page_cfg, auto_prompts=auto_prompts[:6],
        detail_notes="",
    )


def run_audit(config: AuditConfig, progress_cb=None) -> list[PageResult]:
    results = []
    for i, page_cfg in enumerate(config.pages):
        if progress_cb: progress_cb(i, len(config.pages), page_cfg.url)
        title, text, links, raw = fetch_page(page_cfg.url)
        result = score_page(page_cfg.url, title, text, links, raw,
                            page_cfg, config.selected_llms, config.gemini_api_key)
        results.append(result)
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  METRIC METADATA
# ─────────────────────────────────────────────────────────────────────────────

METRIC_META = [
    {"key":"cqs","name":"Citation Quality Score (CQS)","weight":"Composite",
     "short":"CQS",
     "measures":"Weighted average of all 16 metrics below.",
     "why":"The headline score (0 to 100). Pages scoring 70 or above achieve a 78% cross-engine citation rate (GEO-16 study).",
     "ranges":"70 and above: Strong. 45 to 69: Moderate. Below 45: Needs Work."},
    {"key":"citation_density","name":"Citation Density","weight":"9%","short":"CiteDens",
     "measures":"Inline citation patterns and external links per 1,000 words.",
     "why":"Perplexity's RAG pipeline up-weights pages with dense citation patterns. Aim for at least 8 per 1,000 words.",
     "ranges":"60 and above: Strong. 35 to 59: Moderate. Below 35: Weak."},
    {"key":"link_ratio","name":"Internal vs External Link Ratio","weight":"4%","short":"LinkRatio",
     "measures":"Percentage of links pointing outside the domain.",
     "why":"30 to 60 percent external signals open, well-researched content.",
     "ranges":"30 to 60 percent external: Strong. Below 15 or above 80 percent: Weak."},
    {"key":"source_diversity","name":"Source Diversity","weight":"7%","short":"Diversity",
     "measures":"Number of distinct external root domains cited.",
     "why":"Seven or more distinct sources signals broad original research.",
     "ranges":"7 or more domains: Strong. 4 to 6: Moderate. Below 4: Weak."},
    {"key":"authority","name":"Authority Signal Score","weight":"13%","short":"Authority",
     "measures":"Average domain authority of cited external sources.",
     "why":"Google AIO has a 4.2x higher odds ratio for pages citing .gov, .edu, or peer-reviewed journals.",
     "ranges":"75 and above: Strong. 50 to 74: Moderate. Below 50: Weak."},
    {"key":"topical_relevance","name":"Topical Relevance","weight":"12%","short":"Topical",
     "measures":"Overlap between this page's own keywords and text surrounding citation patterns.",
     "why":"Citations near off-topic sentences do not count. Each page scored against its own keywords only.",
     "ranges":"65 and above: Strong. 35 to 64: Moderate. Below 35: Weak."},
    {"key":"unsupported_claims","name":"Unsupported Claims","weight":"9%","short":"Unsupported",
     "measures":"Sentences with strong assertion language lacking a nearby citation.",
     "why":"Each unverified bold claim reduces citation probability by approximately 11 points.",
     "ranges":"Zero claims: 100. Each additional claim deducts 11 points."},
    {"key":"placement","name":"Citation Placement","weight":"6%","short":"Placement",
     "measures":"Whether citations appear across introduction, body, and conclusion.",
     "why":"90 percent of top Perplexity citations have evidence in the first visible section.",
     "ranges":"All three zones: Strong. One to two zones: Moderate. None: Weak."},
    {"key":"geo_readiness","name":"GEO / AI-Citation Readiness","weight":"9%","short":"GEO",
     "measures":"Density of direct-answer passages, FAQ blocks, definitions, and numerical data.",
     "why":"Pages with Q&A patterns are 3 to 5 times more likely to be cited verbatim by AI Overviews.",
     "ranges":"70 and above: Strong. 40 to 69: Moderate. Below 40: Weak."},
    {"key":"structure","name":"Structure Score","weight":"6%","short":"Structure",
     "measures":"Section headings, numbers, appropriate length, and intro/conclusion signals.",
     "why":"AI crawlers parse structure before content. Google AIO prefers Semantic HTML.",
     "ranges":"70 and above: Strong. 45 to 69: Moderate. Below 45: Weak."},
    {"key":"freshness","name":"Content Freshness","weight":"4%","short":"Freshness",
     "measures":"Presence of current or recent year references in body text.",
     "why":"Freshness is one of the Big Three GEO-16 pillars alongside Schema and Metadata.",
     "ranges":"Current year: 88. Previous year: 70. Two years ago: 50. Older: 28."},
    {"key":"schema_signals","name":"Schema and Structured Data","weight":"6%","short":"Schema",
     "measures":"JSON-LD, Open Graph, FAQ schema, HowTo schema, and breadcrumb markup.",
     "why":"Schema is the number one GEO-16 pillar for machine-readable content.",
     "ranges":"JSON-LD with FAQ or HowTo plus Open Graph: Strong. Partial: Moderate. None: Weak."},
    {"key":"bluf_score","name":"BLUF Score","weight":"7%","short":"BLUF",
     "measures":"Whether the core answer and primary keywords appear within the first 100 words.",
     "why":"90 percent of top Perplexity citations place the answer in the opening paragraph.",
     "ranges":"Core answer in first 100 words: Strong. Partial: Moderate. Missing: Weak."},
    {"key":"earned_media","name":"Earned Media Signals","weight":"5%","short":"Earned",
     "measures":"Links to or mentions of high-authority third-party platforms.",
     "why":"ChatGPT and Claude return over 80 percent earned media in many sectors.",
     "ranges":"Three or more earned media references: Strong. One to two: Moderate. None: Weak."},
    {"key":"content_depth","name":"Content Depth","weight":"7%","short":"Depth",
     "measures":"How many secondary keywords receive meaningful coverage (2 or more mentions).",
     "why":"Broad secondary keyword coverage expands the citation surface across query fan-out.",
     "ranges":"All secondary keywords covered: Strong. Above 50 percent: Moderate. Below 50 percent: Weak."},
    {"key":"readability","name":"Readability Score","weight":"4%","short":"Readability",
     "measures":"Flesch Reading Ease approximation based on sentence length and word complexity.",
     "why":"AI Overviews favour linguistically predictable content. Target Flesch 60 to 75.",
     "ranges":"Flesch 60 to 75: Strong. 45 to 59 or 76 to 85: Moderate. Below 45 or above 85: Weak."},
    {"key":"meta_freshness","name":"Metadata and Timestamp Freshness","weight":"2%","short":"MetaFresh",
     "measures":"Published or updated timestamps and current-year references in metadata.",
     "why":"Missing or stale timestamps reduce citation probability for time-sensitive queries.",
     "ranges":"Current-year timestamp in metadata: Strong. Generic date: Moderate. None: Weak."},
]


# ─────────────────────────────────────────────────────────────────────────────
#  CHART BUILDERS — ALL USE WHITE BACKGROUNDS FOR PDF PRINT CLARITY
# ─────────────────────────────────────────────────────────────────────────────

def _col(s): return "#22c55e" if s >= 70 else ("#f5b800" if s >= 45 else "#ef4444")
def _pdf_col(s): return "#166534" if s >= 70 else ("#92400e" if s >= 45 else "#991b1b")  # darker for print


def make_word_index_bar(result: PageResult, for_pdf: bool = False):
    """Horizontal bar chart of top 20 words, coloured by relevance."""
    import matplotlib.pyplot as plt

    entries = result.word_index[:20]
    if not entries:
        return None

    bg   = "white"  if for_pdf else "#0d1017"
    fg   = "#111111" if for_pdf else "#c8c6c0"
    grid = "#dddddd" if for_pdf else "#1e2430"
    title_col = "#b08800" if for_pdf else "#f5b800"
    ax_col    = "#555555" if for_pdf else "#7a7870"

    color_map = {
        "Primary":   "#b08800" if for_pdf else "#f5b800",
        "Secondary": "#2563eb",
        "General":   "#555555" if for_pdf else "#6b7280",
    }

    words   = [e.word for e in reversed(entries)]
    counts  = [e.count for e in reversed(entries)]
    colors  = [color_map[e.relevance] for e in reversed(entries)]

    fig, ax = plt.subplots(figsize=(7.5, max(3.5, len(entries) * 0.4 + 0.8)))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    bars = ax.barh(range(len(words)), counts, color=colors, height=0.6, alpha=0.9)
    ax.set_yticks(range(len(words)))
    ax.set_yticklabels(words, color=fg, fontsize=8.5)
    ax.set_xlabel("Word Count", color=ax_col, fontsize=8)
    ax.set_title("Word Index — Top 20 Content Words", color=title_col,
                 fontsize=9.5, fontweight="bold", pad=8)
    ax.tick_params(colors=ax_col, labelsize=8)
    for sp in ax.spines.values(): sp.set_edgecolor(grid)
    ax.grid(axis="x", color=grid, linewidth=0.4, alpha=0.6)

    for bar, count in zip(bars, counts):
        ax.text(count + 0.3, bar.get_y() + bar.get_height()/2, str(count),
                va="center", color=fg, fontsize=7.5)

    # Legend
    from matplotlib.patches import Patch
    legend_els = [Patch(facecolor=color_map["Primary"],   label="Primary keyword"),
                  Patch(facecolor=color_map["Secondary"],  label="Secondary keyword"),
                  Patch(facecolor=color_map["General"],    label="General content")]
    ax.legend(handles=legend_els, loc="lower right", fontsize=7,
              facecolor=bg, edgecolor=grid,
              labelcolor=fg)

    plt.tight_layout(pad=0.6)
    return fig


def make_llm_bar(result: PageResult, for_pdf: bool = False):
    """LLM citation probability chart."""
    import matplotlib.pyplot as plt

    estimates = result.llm_estimates
    if not estimates:
        return None

    bg      = "white"   if for_pdf else "#0d1017"
    fg      = "#111111" if for_pdf else "#c8c6c0"
    grid    = "#dddddd" if for_pdf else "#1e2430"
    ax_col  = "#555555" if for_pdf else "#7a7870"
    tc      = "#b08800" if for_pdf else "#f5b800"

    labels = [e.model for e in estimates]
    probs  = [e.probability for e in estimates]
    colors = [_pdf_col(p) if for_pdf else _col(p) for p in probs]

    fig, ax = plt.subplots(figsize=(7.5, max(2.8, len(labels)*0.65+0.6)))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    bars = ax.barh(range(len(labels)), probs, color=colors, height=0.55, alpha=0.9)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, color=fg, fontsize=8.5)
    ax.set_xlim(0, 108)
    ax.axvline(70, color="#166534" if for_pdf else "#22c55e", lw=0.7, ls="--", alpha=0.5, label="Strong (70+)")
    ax.axvline(45, color="#92400e" if for_pdf else "#f5b800", lw=0.7, ls="--", alpha=0.5, label="Moderate (45+)")
    ax.set_xlabel("Estimated Citation Probability (%)", color=ax_col, fontsize=8)
    ax.set_title("LLM Citation Probability Estimates", color=tc, fontsize=9.5,
                 fontweight="bold", pad=8)
    ax.tick_params(colors=ax_col, labelsize=8)
    for sp in ax.spines.values(): sp.set_edgecolor(grid)
    ax.legend(fontsize=7, facecolor=bg, edgecolor=grid, labelcolor=fg)

    for bar, prob in zip(bars, probs):
        ax.text(prob+1.2, bar.get_y()+bar.get_height()/2, f"{prob}%",
                va="center", color=fg, fontsize=8, fontweight="bold")
    plt.tight_layout(pad=0.6)
    return fig


def make_radar_chart(result: PageResult, for_pdf: bool = False):
    """Radar chart — dark for UI, white for PDF."""
    import matplotlib.pyplot as plt
    import numpy as np

    bg   = "white"   if for_pdf else "#0d1017"
    fg   = "#111111" if for_pdf else "#9a9890"
    ring = "#dddddd" if for_pdf else "#3a4050"
    grid = "#cccccc" if for_pdf else "#1e2430"
    tc   = "#b08800" if for_pdf else "#f5b800"
    fc   = _pdf_col(result.cqs) if for_pdf else _col(result.cqs)

    labels = ["CiteDens","LinkRatio","Diversity","Authority","Topical","Unsupported",
              "Placement","GEO","Structure","Freshness","Schema","BLUF",
              "Earned","Depth","Readability","Meta"]
    vals = [result.scores.citation_density, result.scores.link_ratio,
            result.scores.source_diversity, result.scores.authority,
            result.scores.topical_relevance, result.scores.unsupported_claims,
            result.scores.placement, result.scores.geo_readiness,
            result.scores.structure, result.scores.freshness,
            result.scores.schema_signals, result.scores.bluf_score,
            result.scores.earned_media, result.scores.content_depth,
            result.scores.readability, result.scores.meta_freshness]
    N = len(labels)
    angles = [n/N*2*np.pi for n in range(N)] + [0]
    vals_p = vals + vals[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
    ax.set_theta_offset(np.pi/2); ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1]); ax.set_xticklabels(labels, color=fg, fontsize=6.5)
    ax.set_ylim(0, 100); ax.set_yticks([25,50,75,100])
    ax.set_yticklabels(["25","50","75","100"], color=ring, fontsize=5.5)
    ax.grid(color=grid, linewidth=0.5); ax.spines["polar"].set_color(grid)
    ax.plot(angles, vals_p, color=fc, linewidth=1.8)
    ax.fill(angles, vals_p, alpha=0.16, color=fc)
    ax.set_title(f"CQS {result.cqs}/100", color=tc, fontsize=11, fontweight="bold", pad=14)
    plt.tight_layout(); return fig


def make_bar_chart(results, for_pdf: bool = False):
    """CQS comparison bar chart."""
    import matplotlib.pyplot as plt

    bg   = "white"   if for_pdf else "#0d1017"
    fg   = "#111111" if for_pdf else "#c8c6c0"
    grid = "#dddddd" if for_pdf else "#1e2430"
    ax_c = "#555555" if for_pdf else "#7a7870"
    tc   = "#b08800" if for_pdf else "#f5b800"

    fig, ax = plt.subplots(figsize=(9, max(2.8, len(results)*0.8)))
    fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
    titles = [r.title[:36]+"..." if len(r.title)>36 else r.title for r in results]
    scores = [r.cqs for r in results]
    colors = [_pdf_col(s) if for_pdf else _col(s) for s in scores]
    bars = ax.barh(range(len(scores)), scores, color=colors, height=0.52, alpha=0.9)
    ax.set_yticks(range(len(scores))); ax.set_yticklabels(titles, color=fg, fontsize=9)
    ax.set_xlabel("Citation Quality Score (CQS)", color=ax_c, fontsize=9)
    ax.set_xlim(0, 108)
    ax.axvline(70, color="#166534" if for_pdf else "#22c55e", lw=0.8, ls="--", alpha=0.5, label="Strong (70+)")
    ax.axvline(45, color="#92400e" if for_pdf else "#f5b800", lw=0.8, ls="--", alpha=0.5, label="Moderate (45+)")
    ax.legend(fontsize=7, facecolor=bg, edgecolor=grid, labelcolor=fg)
    ax.set_title("Citation Quality Score — All Pages", color=tc, fontsize=10, fontweight="bold", pad=8)
    ax.tick_params(colors=ax_c)
    for sp in ax.spines.values(): sp.set_edgecolor(grid)
    for bar, sc in zip(bars, scores):
        ax.text(sc+1.2, bar.get_y()+bar.get_height()/2, str(sc),
                va="center", color=fg, fontsize=9, fontweight="bold")
    plt.tight_layout(pad=0.8); return fig


def make_metric_heatmap(results, for_pdf: bool = False):
    """16-metric heatmap — white bg for PDF."""
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap

    bg   = "white"   if for_pdf else "#0a0c10"
    fg   = "#111111" if for_pdf else "#c8c6c0"
    xfg  = "#333333" if for_pdf else "#9a9890"
    tc   = "#b08800" if for_pdf else "#f5b800"

    keys = ["citation_density","link_ratio","source_diversity","authority",
            "topical_relevance","unsupported_claims","placement","geo_readiness",
            "structure","freshness","schema_signals","bluf_score",
            "earned_media","content_depth","readability","meta_freshness"]
    xlabels = ["CiteDens","Links","Divrsty","Authority","Topical","Unsupd",
               "Placmnt","GEO","Struct","Fresh","Schema","BLUF",
               "Earned","Depth","Readble","Meta"]
    data    = [[getattr(r.scores,k) for k in keys] for r in results]
    ylabels = [r.title[:26]+"..." if len(r.title)>26 else r.title for r in results]
    arr     = np.array(data, dtype=float)

    fig, ax = plt.subplots(figsize=(14, max(2.8, len(results)*0.8+1.2)))
    fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
    if for_pdf:
        cmap = LinearSegmentedColormap.from_list("geo_p",["#ffefef","#fff3cd","#d1fae5"],N=256)
    else:
        cmap = LinearSegmentedColormap.from_list("geo_d",["#400000","#7a3500","#0d3a1a"],N=256)

    im = ax.imshow(arr, cmap=cmap, aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(range(len(xlabels)))
    ax.set_xticklabels(xlabels, rotation=40, ha="right", color=xfg, fontsize=8)
    ax.set_yticks(range(len(ylabels)))
    ax.set_yticklabels(ylabels, color=fg, fontsize=8.5)
    ax.set_title("16-Metric Heatmap — All Pages", color=tc, fontsize=10, fontweight="bold", pad=10)
    for i in range(len(results)):
        for j in range(len(keys)):
            ax.text(j, i, str(int(arr[i,j])), ha="center", va="center",
                    color="#333333" if for_pdf else "#e8e6e0", fontsize=6.5, fontweight="bold")
    cb = plt.colorbar(im, ax=ax, pad=0.01, shrink=0.75)
    cb.ax.yaxis.set_tick_params(color="#555555" if for_pdf else "#3a4050", labelsize=7)
    plt.tight_layout(pad=0.6); return fig


def make_topic_coverage_chart(results, for_pdf: bool = False):
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap

    all_kws: list[str] = []
    for r in results:
        for kw in r.page_cfg.primary_keywords + r.page_cfg.secondary_keywords:
            if kw not in all_kws: all_kws.append(kw)
    if not all_kws or len(all_kws) < 2: return None

    bg  = "white"   if for_pdf else "#0d1017"
    fg  = "#111111" if for_pdf else "#c8c6c0"
    tc  = "#b08800" if for_pdf else "#f5b800"

    arr     = np.array([[min(r.topic_hits.get(kw,0),15) for kw in all_kws] for r in results], dtype=float)
    ylabels = [r.title[:24]+"..." if len(r.title)>24 else r.title for r in results]
    xlabels = [kw[:16]+"..." if len(kw)>16 else kw for kw in all_kws]

    fig, ax = plt.subplots(figsize=(max(7,len(all_kws)*1.4), max(2.5,len(results)*0.8+1)))
    fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
    cmap = LinearSegmentedColormap.from_list("tc", (["#fff3cd","#fde68a","#d1fae5"] if for_pdf else ["#3a0505","#854d0e","#14532d"]), N=256)
    im = ax.imshow(arr, cmap=cmap, aspect="auto", vmin=0, vmax=15)
    ax.set_xticks(range(len(xlabels))); ax.set_xticklabels(xlabels, rotation=30, ha="right", color=fg, fontsize=9)
    ax.set_yticks(range(len(ylabels))); ax.set_yticklabels(ylabels, color=fg, fontsize=9)
    ax.set_title("Topic Coverage Matrix", color=tc, fontsize=10, fontweight="bold", pad=8)
    for i in range(len(results)):
        for j in range(len(all_kws)):
            v = int(arr[i,j])
            ax.text(j, i, str(v) if v>0 else "0", ha="center", va="center",
                    color="#333333" if for_pdf else "#e8e6e0", fontsize=8, fontweight="bold")
    plt.tight_layout(pad=0.6); return fig


# ─────────────────────────────────────────────────────────────────────────────
#  PDF BUILDER — all fixes applied
# ─────────────────────────────────────────────────────────────────────────────

def build_pdf(results: list[PageResult], config: AuditConfig,
              notes_md: str, detail_notes_map: dict[str, str] | None = None) -> bytes:

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors as C
    from reportlab.lib.units import cm
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
    from reportlab.lib.styles import ParagraphStyle as PS
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether, PageBreak, Image as RLImage,
    )
    import matplotlib.pyplot as plt

    detail_notes_map = detail_notes_map or {}
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2.2*cm)

    # Clean print palette
    DARK   = C.HexColor("#111111"); SUB  = C.HexColor("#333333")
    MID    = C.HexColor("#555555"); LIGHT= C.HexColor("#888888")
    ACCENT = C.HexColor("#b08800")
    GREEN  = C.HexColor("#166534"); AMBER= C.HexColor("#92400e"); RED= C.HexColor("#991b1b")
    ROW1   = C.HexColor("#f8f6f0"); ROW2 = C.white; HDR= C.HexColor("#1a1a1a")
    BORDER = C.HexColor("#d0ccc0")
    today  = datetime.datetime.now().strftime("%B %d, %Y")

    def p(txt, **kw): return Paragraph(str(txt), PS("x", **kw))
    def tc(s): return GREEN if s>=70 else (AMBER if s>=45 else RED)
    def sp(h=8): return Spacer(1,h)
    def hr(t=0.5): return HRFlowable(width="100%", thickness=t, color=BORDER, spaceBefore=5, spaceAfter=5)
    def gold_hr(): return HRFlowable(width="100%", thickness=1.5, color=ACCENT, spaceBefore=0, spaceAfter=10)
    def chart_img(fig, w_cm, h_cm):
        buf2 = io.BytesIO()
        fig.savefig(buf2, format="png", dpi=150, facecolor="white", bbox_inches="tight")
        plt.close(fig); buf2.seek(0)
        return RLImage(buf2, width=w_cm*cm, height=h_cm*cm)

    story = []

    # ── Cover ──────────────────────────────────────────────────────────────────
    # FIX 1: Clean title
    story.append(p(config.brand_name, fontSize=11, fontName="Helvetica-Bold",
                   textColor=ACCENT, spaceAfter=3))
    story.append(p("AI Citation Analysis Report", fontSize=22,   # <-- FIXED TITLE
                   fontName="Helvetica-Bold", textColor=DARK, spaceAfter=5))
    story.append(gold_hr())

    meta_rows = [
        [p("Client:",        fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(config.client_name or "Not specified", fontName="Helvetica", fontSize=9.5, textColor=DARK),
         p("Report Date:",   fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(today,            fontName="Helvetica", fontSize=9.5, textColor=DARK)],
        [p("Pages Audited:", fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(str(len(results)), fontName="Helvetica", fontSize=9.5, textColor=DARK),
         p("Prepared by:",   fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(config.preparer or "Not specified", fontName="Helvetica", fontSize=9.5, textColor=DARK)],
        [p("LLMs Assessed:", fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(", ".join(config.selected_llms[:4]) + ("..." if len(config.selected_llms)>4 else ""),
           fontName="Helvetica", fontSize=9, textColor=DARK),
         p("Package:",       fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT),
         p(config.package,   fontName="Helvetica", fontSize=9.5, textColor=DARK)],
    ]
    mt = Table(meta_rows, colWidths=[3.5*cm, 6*cm, 3.5*cm, 4.5*cm])
    mt.setStyle(TableStyle([
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[ROW1,ROW2]),
        ("GRID",(0,0),(-1,-1),0.4,BORDER),
        ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),8),
    ]))
    story += [mt, sp(12)]

    # ── Executive summary ──────────────────────────────────────────────────────
    if notes_md.strip():
        story.append(p("Executive Summary", fontSize=14, fontName="Helvetica-Bold",
                       textColor=ACCENT, spaceBefore=8, spaceAfter=5))
        story.append(gold_hr())
        for line in notes_md.splitlines():
            line = line.strip()
            if not line:                  story.append(sp(4))
            elif line.startswith("# "):   story.append(p(line[2:], fontSize=13, fontName="Helvetica-Bold", textColor=ACCENT, spaceBefore=10, spaceAfter=3))
            elif line.startswith("## "):  story.append(p(line[3:], fontSize=11, fontName="Helvetica-Bold", textColor=DARK, spaceBefore=7, spaceAfter=2))
            elif line.startswith("### "): story.append(p(line[4:], fontSize=10, fontName="Helvetica-Bold", textColor=SUB, spaceBefore=5, spaceAfter=2))
            elif line.startswith(("- ","* ")): story.append(p(f"  {line[2:]}", fontSize=9.5, fontName="Helvetica", textColor=SUB, leftIndent=14, spaceAfter=2))
            elif re.match(r'^\d+\. ',line): story.append(p(f"  {line}", fontSize=9.5, fontName="Helvetica", textColor=SUB, leftIndent=14, spaceAfter=2))
            elif line.startswith("> "):  story.append(p(line[2:], fontSize=9, fontName="Helvetica-Oblique", textColor=MID, leftIndent=18, spaceAfter=2))
            elif line == "---":          story.append(hr())
            else:
                cl = re.sub(r'\*\*(.+?)\*\*',r'\1',line); cl = re.sub(r'\*(.+?)\*',r'\1',cl)
                story.append(p(cl, fontSize=9.5, fontName="Helvetica", textColor=SUB, leading=14, spaceAfter=3))
        story.append(sp(10))

    # ── KPI overview ───────────────────────────────────────────────────────────
    sorted_r = sorted(results, key=lambda x: x.cqs)
    avg_cqs  = int(sum(r.cqs for r in results)/len(results))
    n_strong = sum(1 for r in results if r.cqs>=70)
    n_weak   = sum(1 for r in results if r.cqs<45)
    avg_wc   = int(sum(r.word_count for r in results)/len(results))

    story.append(p("Audit Overview", fontSize=14, fontName="Helvetica-Bold",
                   textColor=ACCENT, spaceBefore=4, spaceAfter=5))
    story.append(gold_hr())

    kpi_d = [
        [p("Metric",fontName="Helvetica-Bold",fontSize=9,textColor=C.white),
         p("Value", fontName="Helvetica-Bold",fontSize=9,textColor=C.white),
         p("Assessment",fontName="Helvetica-Bold",fontSize=9,textColor=C.white)],
        [p("Average Citation Quality Score",fontName="Helvetica",fontSize=9.5,textColor=DARK),
         p(f"{avg_cqs} / 100",fontName="Helvetica-Bold",fontSize=9.5,textColor=tc(avg_cqs)),
         p("Good" if avg_cqs>=65 else "Needs Improvement",fontSize=9.5,fontName="Helvetica",textColor=SUB)],
        [p("Strong Pages (70 and above)",fontName="Helvetica",fontSize=9.5,textColor=DARK),
         p(f"{n_strong} of {len(results)}",fontName="Helvetica-Bold",fontSize=9.5,textColor=GREEN if n_strong>0 else RED),
         p("Good standing" if n_strong>=max(1,len(results)//2) else "Low",fontSize=9.5,fontName="Helvetica",textColor=SUB)],
        [p("Pages Needing Attention",fontName="Helvetica",fontSize=9.5,textColor=DARK),
         p(f"{n_weak} of {len(results)}",fontName="Helvetica-Bold",fontSize=9.5,textColor=RED if n_weak>0 else GREEN),
         p("Action Required" if n_weak>0 else "None",fontSize=9.5,fontName="Helvetica",textColor=SUB)],
        [p("Average Word Count",fontName="Helvetica",fontSize=9.5,textColor=DARK),
         p(f"{avg_wc:,}",fontName="Helvetica-Bold",fontSize=9.5,textColor=DARK),
         p("Good" if avg_wc>=800 else "Too Short",fontSize=9.5,fontName="Helvetica",textColor=SUB)],
        [p("LLMs in Assessment",fontName="Helvetica",fontSize=9.5,textColor=DARK),
         p(str(len(config.selected_llms)),fontName="Helvetica-Bold",fontSize=9.5,textColor=DARK),
         p(", ".join(config.selected_llms[:3])+("..." if len(config.selected_llms)>3 else ""),
           fontSize=9,fontName="Helvetica-Oblique",textColor=MID)],
    ]
    kt = Table(kpi_d, colWidths=[8.5*cm,4*cm,5*cm])
    kt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),HDR), ("ROWBACKGROUNDS",(0,1),(-1,-1),[ROW1,ROW2]),
        ("GRID",(0,0),(-1,-1),0.4,BORDER),
        ("TOPPADDING",(0,0),(-1,-1),5), ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),8),
    ]))
    story += [kt, sp(12)]

    # FIX 2: white-background CQS bar chart
    story.append(chart_img(make_bar_chart(results, for_pdf=True),
                           w_cm=16, h_cm=max(4, len(results)*1.5)))
    story.append(sp(12))

    # ── FIX 3: Score breakdown table — full metric names, vertical layout ──────
    if config.inc_table:
        story.append(PageBreak())
        story.append(p("Score Breakdown — All 16 Metrics", fontSize=14,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceAfter=5))
        story.append(gold_hr())

        # Vertical table: rows = metrics, columns = pages
        metric_keys  = [m["key"] for m in METRIC_META if m["key"] != "cqs"]
        metric_names = [m["name"] for m in METRIC_META if m["key"] != "cqs"]
        metric_weights = [m["weight"] for m in METRIC_META if m["key"] != "cqs"]

        # Header row: Metric | Weight | page1 | page2 ...
        hdr = [p("Metric", fontName="Helvetica-Bold", fontSize=8, textColor=C.white),
               p("Wt.", fontName="Helvetica-Bold", fontSize=8, textColor=C.white)]
        for r in sorted_r:
            hdr.append(p(r.title[:18]+"..." if len(r.title)>18 else r.title,
                         fontName="Helvetica-Bold", fontSize=7.5, textColor=C.white))

        tbl_data = [hdr]
        for key, name, weight in zip(metric_keys, metric_names, metric_weights):
            row = [p(name,   fontName="Helvetica", fontSize=8, textColor=DARK),
                   p(weight, fontName="Helvetica", fontSize=7.5, textColor=MID)]
            for r in sorted_r:
                score = getattr(r.scores, key)
                row.append(p(str(score), fontName="Helvetica-Bold", fontSize=8.5,
                             textColor=tc(score), alignment=TA_CENTER))
            tbl_data.append(row)

        # Also add CQS as last row
        cqs_row = [p("CQS (Overall)", fontName="Helvetica-Bold", fontSize=8.5, textColor=ACCENT),
                   p("—", fontName="Helvetica", fontSize=7.5, textColor=MID)]
        for r in sorted_r:
            cqs_row.append(p(str(r.cqs), fontName="Helvetica-Bold", fontSize=9,
                             textColor=tc(r.cqs), alignment=TA_CENTER))
        tbl_data.append(cqs_row)

        n_pages    = len(sorted_r)
        page_col_w = (17.5*cm - 3.5*cm - 1.2*cm) / max(n_pages, 1)
        col_widths = [3.5*cm, 1.2*cm] + [page_col_w]*n_pages

        bt = Table(tbl_data, colWidths=col_widths)
        bt.setStyle(TableStyle([
            ("BACKGROUND",   (0,0),(-1,0), HDR),
            ("BACKGROUND",   (0,-1),(-1,-1), C.HexColor("#f0ece0")),
            ("ROWBACKGROUNDS",(0,1),(-1,-2),[ROW1,ROW2]),
            ("GRID",         (0,0),(-1,-1), 0.3, BORDER),
            ("ALIGN",        (2,0),(-1,-1), "CENTER"),
            ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
            ("TOPPADDING",   (0,0),(-1,-1), 5),
            ("BOTTOMPADDING",(0,0),(-1,-1), 5),
            ("LEFTPADDING",  (0,0),(-1,-1), 6),
            ("RIGHTPADDING", (0,0),(-1,-1), 6),
        ]))
        story += [bt, sp(12)]

        # FIX 2: white-background heatmap
        story.append(chart_img(make_metric_heatmap(results, for_pdf=True),
                               w_cm=17, h_cm=max(4, len(results)*1.2+2)))
        story.append(sp(10))

        ftc = make_topic_coverage_chart(results, for_pdf=True)
        if ftc:
            story.append(chart_img(ftc, w_cm=16, h_cm=max(3, len(results)*1.0+2)))
            story.append(sp(10))

    # ── Per-page detail ────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(p("Detailed Page Findings", fontSize=14, fontName="Helvetica-Bold",
                   textColor=ACCENT, spaceAfter=5))
    story.append(gold_hr())

    for idx, r in enumerate(sorted_r, 1):
        els = []
        hdr_row = Table([[
            p(f"{idx}. {r.title[:55]}", fontName="Helvetica-Bold", fontSize=11, textColor=DARK),
            p(f"CQS {r.cqs} / 100", fontName="Helvetica-Bold", fontSize=11,
              textColor=tc(r.cqs), alignment=TA_RIGHT),
        ]], colWidths=[13.5*cm, 4*cm])
        hdr_row.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),0)]))
        els.append(hdr_row)
        els.append(p(r.url[:90], fontName="Courier", fontSize=7.5, textColor=LIGHT, spaceAfter=4))

        # Keyword context
        for label, kws in [("Primary Keywords", r.page_cfg.primary_keywords),
                            ("Secondary Keywords", r.page_cfg.secondary_keywords)]:
            if kws:
                els.append(p(f"{label}:  {', '.join(kws)}", fontName="Helvetica-Oblique",
                             fontSize=8.5, textColor=MID, spaceAfter=2))
        if r.page_cfg.custom_prompt:
            els.append(p(f"Custom Prompt:  {r.page_cfg.custom_prompt}", fontName="Helvetica-Oblique",
                         fontSize=8.5, textColor=MID, spaceAfter=2))
        els.append(sp(6))

        # FIX 4: Detail notes — auditor-written per-page section
        page_notes = detail_notes_map.get(r.url, "") or r.detail_notes
        if page_notes.strip():
            els.append(p("Auditor Analysis", fontName="Helvetica-Bold", fontSize=9.5,
                         textColor=ACCENT, spaceAfter=3))
            for line in page_notes.splitlines():
                line = line.strip()
                if not line: els.append(sp(3))
                elif line.startswith("## "): els.append(p(line[3:], fontSize=10, fontName="Helvetica-Bold", textColor=DARK, spaceAfter=2))
                elif line.startswith("- "): els.append(p(f"  {line[2:]}", fontSize=9, fontName="Helvetica", textColor=SUB, leftIndent=12, spaceAfter=2))
                elif re.match(r'^\d+\. ',line): els.append(p(f"  {line}", fontSize=9, fontName="Helvetica", textColor=SUB, leftIndent=12, spaceAfter=2))
                else:
                    cl = re.sub(r'\*\*(.+?)\*\*',r'\1',line); cl = re.sub(r'\*(.+?)\*',r'\1',cl)
                    els.append(p(cl, fontSize=9, fontName="Helvetica", textColor=SUB, leading=13, spaceAfter=2))
            els.append(sp(6))
        else:
            els.append(p("Auditor Analysis", fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT, spaceAfter=2))
            els.append(p("(No auditor notes provided for this page. Use the Detail Notes editor in the tool to add page-specific analysis before generating the report.)",
                         fontName="Helvetica-Oblique", fontSize=8.5, textColor=LIGHT, spaceAfter=6))

        # Charts side by side: radar + LLM bar
        radar_fig = make_radar_chart(r, for_pdf=True)
        llm_fig   = make_llm_bar(r, for_pdf=True)

        if llm_fig:
            chart_row = Table([[
                chart_img(radar_fig, 7.5, 7.5),
                chart_img(llm_fig, 8.5, 7.5),
            ]], colWidths=[8*cm, 9*cm])
            chart_row.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]))
            els.append(chart_row)
        else:
            els.append(chart_img(radar_fig, 7.5, 7.5))

        els.append(sp(6))

        # Keyword coverage table
        all_kws = r.page_cfg.primary_keywords + r.page_cfg.secondary_keywords
        if all_kws:
            tc_rows = [[
                p("Keyword",  fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
                p("Type",     fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
                p("Mentions", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
                p("Coverage", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
            ]]
            for kw in all_kws:
                ktype = "Primary" if kw in r.page_cfg.primary_keywords else "Secondary"
                hits  = r.topic_hits.get(kw,0)
                cov   = "Strong" if hits>=5 else ("Moderate" if hits>=2 else "Weak")
                cc    = GREEN if cov=="Strong" else (AMBER if cov=="Moderate" else RED)
                tc_rows.append([
                    p(kw[:35], fontName="Helvetica", fontSize=8.5, textColor=DARK),
                    p(ktype,   fontName="Helvetica-Oblique", fontSize=8.5, textColor=MID),
                    p(str(hits),fontName="Helvetica-Bold", fontSize=8.5, textColor=cc),
                    p(cov,     fontName="Helvetica-Bold", fontSize=8.5, textColor=cc),
                ])
            tct = Table(tc_rows, colWidths=[7*cm,2.5*cm,2.5*cm,5.5*cm])
            tct.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,0),HDR), ("ROWBACKGROUNDS",(0,1),(-1,-1),[ROW1,ROW2]),
                ("GRID",(0,0),(-1,-1),0.3,BORDER),
                ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
                ("LEFTPADDING",(0,0),(-1,-1),7),
            ]))
            els.append(p("Keyword Coverage", fontName="Helvetica-Bold", fontSize=9,
                         textColor=DARK, spaceBefore=4, spaceAfter=3))
            els += [tct, sp(6)]

        # LLM signals table
        if r.llm_estimates:
            llm_rows = [[
                p("LLM Model",          fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
                p("Prob.",              fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
                p("Page-Specific Signal", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
            ]]
            for est in r.llm_estimates:
                llm_rows.append([
                    p(est.model, fontName="Helvetica-Bold", fontSize=8.5, textColor=DARK),
                    p(f"{est.probability}%", fontName="Helvetica-Bold", fontSize=8.5, textColor=tc(est.probability)),
                    p(est.signal, fontName="Helvetica", fontSize=8.5, textColor=SUB),
                ])
            llm_t = Table(llm_rows, colWidths=[3.5*cm, 1.5*cm, 12.5*cm])
            llm_t.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,0),HDR), ("ROWBACKGROUNDS",(0,1),(-1,-1),[ROW1,ROW2]),
                ("GRID",(0,0),(-1,-1),0.3,BORDER),
                ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
                ("LEFTPADDING",(0,0),(-1,-1),7), ("VALIGN",(0,0),(-1,-1),"TOP"),
            ]))
            els.append(p("LLM Citation Estimates", fontName="Helvetica-Bold", fontSize=9,
                         textColor=DARK, spaceBefore=4, spaceAfter=3))
            els += [llm_t, sp(6)]

        # Auto prompts
        if r.auto_prompts:
            els.append(p("Suggested Search Prompts", fontName="Helvetica-Bold", fontSize=9,
                         textColor=DARK, spaceAfter=3))
            for i, prompt in enumerate(r.auto_prompts, 1):
                els.append(p(f"  {i}. {prompt}", fontName="Helvetica", fontSize=8.5,
                             textColor=MID, leftIndent=12, spaceAfter=2))
            els.append(sp(5))

        # Recommendations
        if config.inc_recs and r.recommendations:
            els.append(p("Recommendations", fontName="Helvetica-Bold", fontSize=9,
                         textColor=DARK, spaceAfter=3))
            for i, rec in enumerate(r.recommendations, 1):
                els.append(p(f"  {i}. {rec}", fontName="Helvetica", fontSize=9,
                             textColor=SUB, leftIndent=12, leading=13, spaceAfter=2))
            els.append(sp(5))

        # FIX 7: Word index as bar chart
        if r.word_index:
            wi_fig = make_word_index_bar(r, for_pdf=True)
            if wi_fig:
                els.append(p("Word Index", fontName="Helvetica-Bold", fontSize=9,
                             textColor=DARK, spaceBefore=4, spaceAfter=3))
                els.append(chart_img(wi_fig, 16, max(4, len(r.word_index[:20])*0.42+0.8)))
                els.append(sp(5))

        els.append(HRFlowable(width="100%", thickness=0.4, color=BORDER, spaceBefore=10, spaceAfter=6))
        story.append(KeepTogether(els))

    # ── FIX 8: Comprehensive Appendix ─────────────────────────────────────────
    if config.inc_appendix:
        story.append(PageBreak())
        story.append(p("Appendix: Methodology and Metric Reference", fontSize=14,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceAfter=4))
        story.append(p(f"Compiled by {config.brand_name}   |   {today}",
                       fontName="Helvetica", fontSize=8.5, textColor=LIGHT, spaceAfter=10))
        story.append(gold_hr())

        # A. CQS Formula
        story.append(p("A. The Citation Quality Score (CQS)", fontSize=12,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceBefore=6, spaceAfter=4))
        story.append(p(
            "The CQS is a weighted composite score from 0 to 100 representing a page's overall "
            "AI-citation readiness. It is calculated as the sum of each metric score multiplied "
            "by its assigned weight. A score of 70 or above correlates with a 78% cross-engine "
            "citation rate across Google AI Overview, Perplexity, and Brave AI, per the published "
            "GEO-16 academic study.",
            fontName="Helvetica", fontSize=9.5, textColor=SUB, leading=14, spaceAfter=6))

        cqs_rows = [[
            p("Metric", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
            p("Weight", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
            p("Contribution to CQS", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
        ]]
        for m in METRIC_META:
            if m["key"] == "cqs": continue
            cqs_rows.append([
                p(m["name"], fontName="Helvetica", fontSize=8.5, textColor=DARK),
                p(m["weight"], fontName="Helvetica-Bold", fontSize=8.5, textColor=ACCENT),
                p(f"Score x {m['weight']} added to total", fontName="Helvetica", fontSize=8, textColor=MID),
            ])
        cqs_t = Table(cqs_rows, colWidths=[7*cm, 2*cm, 8.5*cm])
        cqs_t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),HDR), ("ROWBACKGROUNDS",(0,1),(-1,-1),[ROW1,ROW2]),
            ("GRID",(0,0),(-1,-1),0.3,BORDER),
            ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
            ("LEFTPADDING",(0,0),(-1,-1),7),
        ]))
        story += [cqs_t, sp(14)]

        # B. LLM Citation Simulation Model
        story.append(p("B. LLM Citation Probability Simulation", fontSize=12,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceBefore=6, spaceAfter=4))
        story.append(p(
            "Citation probability estimates are heuristic models — no external API calls are made. "
            "Each model's estimate is calculated by weighting the 16 GEO metrics according to "
            "published research on what signals each AI system prioritises during retrieval. "
            "These are directional estimates, not guarantees. Probabilities range from 5% to 95%.",
            fontName="Helvetica", fontSize=9.5, textColor=SUB, leading=14, spaceAfter=6))

        llm_model_rows = [[
            p("LLM Model", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
            p("Primary Signals Weighted", fontName="Helvetica-Bold", fontSize=8.5, textColor=C.white),
        ]]
        llm_signal_map = [
            ("Google AI Overview", "Schema (22%), Freshness (18%), Structure (15%), BLUF (15%), Authority (15%), Meta Freshness (15%)"),
            ("ChatGPT (GPT-4o)",   "Authority (25%), Earned Media (20%), Citation Density (20%), Content Depth (20%), Source Diversity (15%)"),
            ("Perplexity AI",       "BLUF (25%), Citation Density (22%), Placement (20%), Topical Relevance (18%), GEO Readiness (15%)"),
            ("Google Gemini",       "Structure (20%), Schema (18%), Readability (18%), GEO Readiness (18%), Authority (14%), Freshness (12%)"),
            ("Microsoft Copilot",  "Citation Density (20%), Authority (22%), Earned Media (20%), Schema (20%), Structure (18%)"),
            ("Claude (Anthropic)", "Readability (22%), Unsupported Claims (22%), Content Depth (20%), Topical Relevance (18%), Placement (18%)"),
        ]
        for model, signals in llm_signal_map:
            llm_model_rows.append([
                p(model,   fontName="Helvetica-Bold", fontSize=8.5, textColor=DARK),
                p(signals, fontName="Helvetica", fontSize=8, textColor=MID),
            ])
        llm_mt = Table(llm_model_rows, colWidths=[4.5*cm, 13*cm])
        llm_mt.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),HDR), ("ROWBACKGROUNDS",(0,1),(-1,-1),[ROW1,ROW2]),
            ("GRID",(0,0),(-1,-1),0.3,BORDER),
            ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),5),
            ("LEFTPADDING",(0,0),(-1,-1),7), ("VALIGN",(0,0),(-1,-1),"TOP"),
        ]))
        story += [llm_mt, sp(14)]

        # C. Word Index Methodology
        story.append(p("C. Word Index Methodology", fontSize=12,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceBefore=6, spaceAfter=4))
        story.append(p(
            "The Word Index counts the frequency of all significant content words (3+ characters, "
            "excluding stop words such as 'the', 'and', 'is') in the page body text. "
            "Each word is classified by relevance: Primary (appears in the page's primary keywords), "
            "Secondary (appears in secondary keywords), or General (other content vocabulary). "
            "Density is the percentage of total words. Primary keywords appearing frequently signal "
            "strong topical alignment. A high proportion of General words with few Primary words "
            "suggests topic drift.",
            fontName="Helvetica", fontSize=9.5, textColor=SUB, leading=14, spaceAfter=10))

        # D. Per-metric definitions
        story.append(p("D. Individual Metric Definitions", fontSize=12,
                       fontName="Helvetica-Bold", textColor=ACCENT, spaceBefore=6, spaceAfter=8))
        for m in METRIC_META:
            aels = [
                p(f"{m['name']}   |   Weight: {m['weight']}",
                  fontName="Helvetica-Bold", fontSize=10.5, textColor=ACCENT, spaceAfter=2),
                p(f"Measures:          {m['measures']}",
                  fontName="Helvetica-Oblique", fontSize=9, textColor=MID, spaceAfter=3),
                p(f"Why it matters:   {m['why']}",
                  fontName="Helvetica", fontSize=9, textColor=SUB, leading=13, spaceAfter=3),
                p(f"Score guide:       {m['ranges']}",
                  fontName="Helvetica-Bold", fontSize=9, textColor=tc(60), spaceAfter=5),
                HRFlowable(width="100%", thickness=0.3, color=BORDER, spaceAfter=8),
            ]
            story.append(KeepTogether(aels))

    # Footer
    story += [sp(16), HRFlowable(width="100%", thickness=0.5, color=BORDER), sp(5)]
    story.append(p(
        f"Report by {config.brand_name}   |   {today}   |   aigeopacific.streamlit.app",
        fontName="Helvetica", fontSize=7.5, textColor=LIGHT, alignment=TA_CENTER))
    story.append(p(
        "Scores are heuristic-based signals indicating AI-citation readiness, not guaranteed rankings.",
        fontName="Helvetica", fontSize=7, textColor=C.HexColor("#bbbbbb"), alignment=TA_CENTER))

    doc.build(story)
    return buf.getvalue()