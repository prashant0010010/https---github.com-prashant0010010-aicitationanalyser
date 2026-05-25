import streamlit as st
import requests
import pdfplumber
import docx
from bs4 import BeautifulSoup
import pandas as pd

from modules.text_cleaner import clean_text
from modules.bert_analyzer import analyze_sentences
from modules.gemini_optimizer import rewrite_article_gemini_v2
from modules.readability_analyzer import analyze_readability


st.set_page_config(
    page_title="AI Semantic Content Rewriter",
    page_icon="🌏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS (Same premium dark UI) ───────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background: #0a0c10 !important;
    color: #e8e6e0 !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] { background: #0d1017 !important; border-right: 1px solid #1e2430; }
header[data-testid="stHeader"] { background: transparent !important; }

/* Section styling */
.sec-label {
    font-family: 'DM Mono', monospace;
    font-size: 1.5rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #f5b800;
    margin-bottom: 0.5rem;
}
.sec-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.9rem;
    color: #f0ede6;
    margin: 0 0 0.8rem;
}
.sec-body {
    color: #7a7870;
    font-size: 0.96rem;
    line-height: 1.65;
    max-width: 680px;
}

/* Cards & Content Blocks */
.content-block {
    background: #0d1017;
    padding: 2rem 1.8rem;
    border-radius: 4px;
    border: 1px solid #1e2430;
    margin-bottom: 1.8rem;
}

/* Input styling */
.stTextArea textarea, .stTextInput input {
    background: #11151f !important;
    color: #e8e6e0 !important;
    border: 1px solid #1e2430 !important;
    border-radius: 4px;
}

/* Button styling */
.stButton button {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    letter-spacing: 0.04em;
    background: #f5b800 !important;
    color: #0a0c10 !important;
    border-radius: 2px;
    padding: 0.75rem 2rem;
    transition: background 0.2s;
}
.stButton button:hover {
    background: #ffd040 !important;
}

/* Dataframe styling */
[data-testid="stDataFrame"] {
    background: #0d1017;
    border: 1px solid #1e2430;
}
</style>
""", unsafe_allow_html=True)

# ── HERO / HOOK SECTION ─────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Gemini AI Optimization</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">AI Semantic Content Rewriter</div>', unsafe_allow_html=True)

st.markdown("""
<div class="sec-body">
<p>Modern search engines and AI assistants evaluate content using <strong>semantic relevance</strong>, not just keywords.</p>

<p>This tool helps you <strong>rewrite articles using Google Gemini AI</strong> to improve:</p>

<ul style="color:#9a9890; line-height:1.7;">
<li>semantic alignment</li>
<li>topical relevance</li>
<li>entity coverage</li>
<li>sentence strength</li>
</ul>

<p>Paste an article, provide a keyword, and generate a <strong>semantically improved version</strong> ready for SEO and AI search systems.</p>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr style="border:1px solid #1a1e28; margin:3rem 0 2.5rem;">', unsafe_allow_html=True)

# ── INPUT SECTION ───────────────────────────────────────────────────────────
st.markdown('<div class="sec-label">Input</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Provide Your Content</div>', unsafe_allow_html=True)

input_type = st.radio(
    "Choose Input Type",
    ["Paste Text", "URL", "Upload File"],
    horizontal=True
)

article_text = ""

# Paste Text
if input_type == "Paste Text":
    article_text = st.text_area("Paste your article here", height=320, placeholder="Paste the full article text...")

# URL Input
elif input_type == "URL":
    url = st.text_input("Enter article URL", placeholder="https://example.com/article")
    if st.button("Extract Content from URL"):
        try:
            page = requests.get(url)
            soup = BeautifulSoup(page.text, "html.parser")
            paragraphs = soup.find_all("p")
            article_text = " ".join([p.get_text() for p in paragraphs])
            st.success("Content extracted successfully")
            st.text_area("Extracted Content", article_text, height=300)
        except:
            st.error("Failed to extract content from URL")

# File Upload
elif input_type == "Upload File":
    uploaded_file = st.file_uploader("Upload article file", type=["txt", "pdf", "docx"])
    if uploaded_file:
        if uploaded_file.type == "text/plain":
            article_text = uploaded_file.read().decode("utf-8")
        elif uploaded_file.type == "application/pdf":
            with pdfplumber.open(uploaded_file) as pdf:
                article_text = "\n".join([page.extract_text() or "" for page in pdf.pages])
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            doc = docx.Document(uploaded_file)
            article_text = "\n".join([p.text for p in doc.paragraphs])
        
        st.text_area("Extracted Content", article_text, height=300)

# Target Keyword
target_keyword = st.text_input("Target Keyword / Topic", placeholder="e.g. best SEO tools 2026")

# ── REWRITE BUTTON ──────────────────────────────────────────────────────────
if st.button("Generate AI Optimized Article", type="primary", use_container_width=True):
    if not article_text.strip():
        st.error("Please provide article content.")
    elif not target_keyword.strip():
        st.error("Please provide a target keyword.")
    else:
        with st.spinner("Optimizing content with Gemini AI..."):
            improved_article = rewrite_article_gemini_v2(
                article_text,
                target_keyword,
                st.secrets.get("GEMINI_API_KEY")
            )

        st.success("Optimization complete!")

        st.markdown('<div class="sec-title" style="font-size:1.6rem;">Optimized Article</div>', unsafe_allow_html=True)
        st.text_area("AI Improved Content", improved_article, height=400)

        # Sentence Comparison
        st.markdown('<div class="sec-title" style="font-size:1.6rem; margin-top:2rem;">Sentence Comparison</div>', unsafe_allow_html=True)

        original_results = analyze_sentences(article_text, target_keyword)
        improved_results = analyze_sentences(improved_article, target_keyword)

        rows = []
        min_len = min(len(original_results), len(improved_results))

        for i in range(min_len):
            old_sentence, old_score, _ = original_results[i]
            new_sentence, new_score, _ = improved_results[i]

            status = "Improved" if new_score > old_score else "Declined" if new_score < old_score else "Same"

            rows.append({
                "Old Sentence": old_sentence,
                "Old Score": round(old_score, 3),
                "New Sentence": new_sentence,
                "New Score": round(new_score, 3),
                "Status": status
            })

        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)

        # Readability
        st.markdown('<div class="sec-title" style="font-size:1.6rem; margin-top:2rem;">Readability Analysis</div>', unsafe_allow_html=True)
        readability = analyze_readability(improved_article)
        st.text(readability)

# ── WHAT THIS TOOL DOES ─────────────────────────────────────────────────────
st.markdown('<hr style="border:1px solid #1a1e28; margin:4rem 0 2.5rem;">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">How It Works</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">What This Tool Does</div>', unsafe_allow_html=True)

st.markdown("""
<div class="content-block">
<p>The AI Content Rewriter analyzes and improves articles using <strong>semantic optimization techniques</strong>.</p>
<p>Instead of simply inserting keywords, the system improves:</p>
<ul style="color:#9a9890;">
<li>topic coverage</li>
<li>contextual meaning</li>
<li>sentence relevance</li>
<li>semantic relationships between ideas</li>
</ul>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="content-block">
<h3 style="color:#f0ede6;">The Problem This Tool Solves</h3>
<p>Many articles rank poorly because they suffer from:</p>
<ul style="color:#9a9890;">
<li>weak topic alignment</li>
<li>low semantic depth</li>
<li>missing entities</li>
<li>sentences drifting off topic</li>
</ul>
<p>This tool helps correct those problems automatically.</p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="content-block">
<h3 style="color:#f0ede6;">How The Tool Works</h3>
<ol style="color:#9a9890; line-height:1.8;">
<li>Your article is analyzed sentence-by-sentence</li>
<li>Each sentence is evaluated using <strong>semantic similarity models</strong></li>
<li>Weak sentences are identified</li>
<li>Google Gemini rewrites the article to improve topical alignment</li>
<li>The improved version is re-analyzed to measure improvement</li>
</ol>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="content-block">
<h3 style="color:#f0ede6;">How Gemini AI Is Used</h3>
<p>This tool uses <strong>Google Gemini API</strong> from Google AI Studio.</p>
<p>Gemini is prompted to:</p>
<ul style="color:#9a9890;">
<li>maintain original meaning</li>
<li>improve semantic alignment</li>
<li>strengthen topic coverage</li>
<li>include relevant contextual terms</li>
</ul>
<p>The result is an article that better matches <strong>modern AI search systems</strong>.</p>
</div>
""", unsafe_allow_html=True)

# ── FAQ SECTION ─────────────────────────────────────────────────────────────
st.markdown('<hr style="border:1px solid #1a1e28; margin:3.5rem 0 2rem;">', unsafe_allow_html=True)
st.markdown('<div class="sec-label">FAQ</div>', unsafe_allow_html=True)
st.markdown('<div class="sec-title">Frequently Asked Questions</div>', unsafe_allow_html=True)

faqs = [
    ("Does this tool replace human writing?", "No. The tool improves structure and semantic alignment, but human editing is still recommended."),
    ("Will rewriting affect my article meaning?", "The system instructs Gemini to preserve the original meaning while improving topical relevance."),
    ("Is the content safe for SEO?", "Yes. The tool focuses on improving semantic signals rather than keyword stuffing."),
    ("Why analyze sentences individually?", "Sentence-level analysis helps detect weak or off-topic sections within the article."),
    ("Why use Gemini AI instead of other models?", "Gemini provides strong reasoning capabilities and performs well for structured content rewriting tasks.")
]

for question, answer in faqs:
    with st.expander(question):
        st.write(answer)

# Footer
st.markdown("""
<div style="margin-top:5rem; padding-top:2rem; border-top:1px solid #1a1e28; text-align:center; color:#3a3e4a; font-family:'DM Mono', monospace; font-size:0.75rem;">
AI Semantic Content Rewriter • Powered by Gemini • Part of AiGeoPacific
</div>
""", unsafe_allow_html=True)