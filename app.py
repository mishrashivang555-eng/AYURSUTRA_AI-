import time
import re
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

V5_FILE = "ayusutra_search_corpus_v5_hindi_meaning_test.csv"
V4_FILE = "ayusutra_search_corpus_v4_charak_corrected.csv"

AYURVEDA_SYNONYMS = {
    "vaman": ["वमन", "vamana", "emesis", "vomiting"],
    "vamana": ["वमन", "vaman", "emesis", "vomiting"],
    "emesis": ["वमन", "vaman", "vamana", "vomiting"],
    "vomiting": ["वमन", "vaman", "vamana", "emesis"],
    "वमन": ["vaman", "vamana", "emesis", "vomiting"],
    "jwara": ["ज्वर", "fever", "ताप"],
    "ज्वर": ["jwara", "fever", "ताप"],
    "fever": ["ज्वर", "jwara", "ताप"],
    "atisara": ["अतिसार", "diarrhoea", "diarrhea"],
    "अतिसार": ["atisara", "diarrhoea", "diarrhea"],
    "kasa": ["कास", "cough"],
    "कास": ["kasa", "cough"],
    "cough": ["कास", "kasa"],
    "shwasa": ["श्वास", "dyspnea", "breathlessness"],
    "श्वास": ["shwasa", "dyspnea", "breathlessness"],
    "dyspnea": ["श्वास", "shwasa"],
    "raktapitta": ["रक्तपित्त"],
    "रक्तपित्त": ["raktapitta"],
}


def expand_search_terms(query):
    cleaned = query.strip().lower()
    terms = [cleaned]
    terms.extend(AYURVEDA_SYNONYMS.get(cleaned, []))
    return list(dict.fromkeys(x for x in terms if x))


@st.cache_data
def load_data():
    folder = Path(__file__).parent
    v5 = folder / V5_FILE
    v4 = folder / V4_FILE

    if v5.exists():
        return pd.read_csv(v5, encoding="utf-8-sig"), V5_FILE

    if v4.exists():
        return pd.read_csv(v4, encoding="utf-8-sig"), V4_FILE

    return None, None


def safe_value(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def safe_number(value):
    if pd.isna(value):
        return ""
    try:
        return str(int(float(value)))
    except (ValueError, TypeError):
        return str(value).strip()


def make_reference(row):
    grantha = safe_value(row.get("grantha", ""))
    sthana = safe_value(row.get("sthana", ""))
    adhyaya = safe_number(row.get("adhyaya_number"))
    shloka = safe_number(row.get("shloka_number"))

    parts = [grantha]

    if sthana:
        parts.append(sthana)

    if adhyaya and shloka:
        parts.append(f"{adhyaya}/{shloka}")
    elif adhyaya:
        parts.append(f"Adhyaya {adhyaya}")

    return " — ".join(parts)


def inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Serif+Devanagari:wght@400;500;600;700&display=swap');

    .stApp {
        background: radial-gradient(circle at 8% 5%, rgba(197,166,106,.13), transparent 24rem),
        linear-gradient(160deg,#f3f7ef,#fffefa 48%,#edf3e9);
        color:#20352c;
        font-family:'DM Sans',sans-serif;
    }

    [data-testid="stHeader"] {
        background:transparent;
    }

    .block-container {
        max-width:1120px;
        padding-top:1.5rem;
        padding-bottom:3rem;
    }

    .hero {
        background:linear-gradient(118deg,#12382c,#1e5942 58%,#2c7050);
        border-radius:26px;
        padding:34px 28px;
        color:white;
        box-shadow:0 18px 45px rgba(22,63,48,.16);
        margin-bottom:22px;
    }

    .hero h1 {
        color:white;
        font-size:clamp(30px,5vw,46px);
        margin:0;
    }

    .hero p {
        color:#e1eee4;
        font-size:15px;
    }

    .hero-tag {
        color:#f0dfb6;
        font-size:11px;
        letter-spacing:.08em;
    }

    .search-panel {
        background:rgba(255,255,255,.85);
        border:1px solid #e2e9df;
        border-radius:22px;
        padding:20px;
        box-shadow:0 10px 30px rgba(36,73,52,.06);
    }

    .stButton>button,
    div[data-testid="stFormSubmitButton"]>button {
        background:linear-gradient(120deg,#194633,#2b7050);
        color:white;
        border:0;
        border-radius:13px;
        min-height:47px;
        font-weight:700;
        width:100%;
    }

    .result-card {
        background:rgba(255,255,255,.96);
        border:1px solid #e1e9df;
        border-radius:19px;
        padding:19px;
        margin:12px 0;
        box-shadow:0 8px 24px rgba(35,66,48,.055);
    }

    .grantha-label {
        color:#245b45;
        font-size:14px;
        font-weight:700;
    }

    .reference {
        display:inline-block;
        background:#f5f0e4;
        color:#745b2e;
        border:1px solid #eadfc6;
        padding:7px 11px;
        border-radius:9px;
        font-size:12px;
        font-weight:700;
        margin:8px 0;
    }

    .sanskrit {
        color:#263a30;
        font-family:'Noto Serif Devanagari',serif;
        font-size:19px;
        line-height:1.9;
        white-space:pre-wrap;
        overflow-wrap:anywhere;
    }

    .meaning-box {
        background:#f0f6ed;
        border-left:4px solid #39764f;
        border-radius:10px;
        padding:13px 15px;
        margin-top:14px;
        color:#234b34;
        font-family:'Noto Serif Devanagari',serif;
        font-size:16px;
        line-height:1.8;
    }

    .meaning-label {
        font-family:'DM Sans',sans-serif;
        font-weight:700;
        font-size:12px;
        color:#39764f;
        margin-bottom:5px;
    }

    .leaf-stage {
        min-height:205px;
        display:flex;
        flex-direction:column;
        align-items:center;
        justify-content:center;
        text-align:center;
        background:rgba(255,255,255,.65);
        border:1px solid #e3ebdf;
        border-radius:20px;
        margin:20px 0;
        padding:18px;
    }

    .leaf {
        font-size:62px;
        animation:leafFloat 1.15s ease-in-out infinite;
    }

    .leaf-caption {
        color:#285a40;
        font-weight:700;
        margin-top:12px;
    }

    .leaf-sub {
        color:#839086;
        font-size:11px;
        margin-top:5px;
    }

    @keyframes leafFloat {
        0%,100% {transform:translateY(2px) rotate(-13deg) scale(.96);}
        50% {transform:translateY(-13px) rotate(13deg) scale(1.08);}
    }

    .footer {
        text-align:center;
        color:#89948a;
        font-size:11px;
        border-top:1px solid #e4ebe1;
        margin-top:35px;
        padding-top:18px;
    }

    @media(max-width:640px) {
        .block-container {padding:1rem .8rem 2rem;}
        .hero {padding:25px 18px;}
        .result-card {padding:15px;}
        .sanskrit {font-size:17px;}
    }
    </style>
    """, unsafe_allow_html=True)


def main():
    inject_styles()

    st.markdown("""
    <div class="hero">
        <div class="hero-tag">CLASSICAL AYURVEDA • DIGITAL KNOWLEDGE</div>
        <h1>🌿 AYURSUTRA AI</h1>
        <p>Explore the wisdom of classical Ayurveda Granthas through intelligent Sanskrit, Hindi and English search.</p>
        <span class="hero-tag">GRANTHA LIBRARY · RESEARCH PROTOTYPE</span>
    </div>
    """, unsafe_allow_html=True)

    data, loaded_file = load_data()

    if data is None:
        st.error("Corpus CSV file not found. Please upload the V5 CSV beside app.py.")
        st.stop()

    required = {"grantha", "original_text"}
    missing = required.difference(data.columns)

    if missing:
        st.error("Missing columns: " + ", ".join(sorted(missing)))
        st.stop()

    if "hindi_meaning" not in data.columns:
        data["hindi_meaning"] = ""

    st.caption("Loaded corpus: " + loaded_file)

    st.markdown("### Discover the Grantha Library")

    st.markdown('<div class="search-panel">', unsafe_allow_html=True)

    with st.form("ayusutra_search_form"):
        a, b = st.columns([2.2, 1])

        with a:
            query = st.text_input(
                "🔎 Search Sanskrit / Hindi / English",
                placeholder="Try: वमन, Vaman, ज्वर, Agni..."
            )

        with b:
            granthas = ["All Granthas"] + sorted(
                data["grantha"].dropna().astype(str).unique().tolist()
            )
            selected = st.selectbox("📚 Choose Grantha", granthas)

        submitted = st.form_submit_button("🍃 Search Ayurveda Wisdom")

    st.markdown("</div>", unsafe_allow_html=True)

    if submitted and query.strip():

        stage = st.empty()

        stage.markdown("""
        <div class="leaf-stage">
            <div class="leaf">🍃</div>
            <div class="leaf-caption">Searching Ancient Ayurveda Wisdom...</div>
            <div class="leaf-sub">Exploring the selected grantha passages</div>
        </div>
        """, unsafe_allow_html=True)

        time.sleep(1)
        stage.empty()

        search_terms = expand_search_terms(query)

        original = data["original_text"].fillna("").astype(str)
        meanings = data["hindi_meaning"].fillna("").astype(str)

        matched = pd.Series(False, index=data.index)

        for term in search_terms:
            matched = matched | original.str.contains(
                re.escape(term), case=False, regex=True, na=False
            )
            matched = matched | meanings.str.contains(
                re.escape(term), case=False, regex=True, na=False
            )

        if selected != "All Granthas":
            matched = matched & data["grantha"].astype(str).eq(selected)

        results = data.loc[matched]

        st.markdown(
            f"### Search Results · {len(results):,} passages found"
        )

        st.caption("Search terms: " + " • ".join(search_terms))

        if results.empty:
            st.warning("No matching passage found. Try another keyword.")

        else:
            for _, row in results.head(100).iterrows():

                grantha = row.get("grantha", "Unknown")
                reference = make_reference(row)
                chapter = safe_value(row.get("adhyaya_name", ""))
                sanskrit = safe_value(row.get("original_text", ""))
                meaning = safe_value(row.get("hindi_meaning", ""))
                xml_id = safe_value(row.get("chapter_xml_id", ""))

                st.markdown('<div class="result-card">', unsafe_allow_html=True)

                st.markdown(
                    f'<div class="grantha-label">🌿 {grantha}</div>',
                    unsafe_allow_html=True
                )

                st.markdown(
                    f'<div class="reference">📖 {reference}</div>',
                    unsafe_allow_html=True
                )

                if chapter:
                    st.caption("अध्याय: " + chapter)

                st.markdown("**मूल संस्कृत श्लोक**")

                st.markdown(
                    f'<div class="sanskrit">{sanskrit}</div>',
                    unsafe_allow_html=True
                )

                if meaning:
                    st.markdown(
                        f'<div class="meaning-box">'
                        f'<div class="meaning-label">हिन्दी अर्थ</div>'
                        f'{meaning}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                    st.caption("अर्थ की स्थिति: AI-निर्मित प्रारम्भिक व्याख्या; विशेषज्ञ समीक्षा अपेक्षित।")
                else:
                    st.info("इस श्लोक का हिन्दी अर्थ अभी उपलब्ध नहीं है।")

                if xml_id:
                    st.caption("Source XML ID: " + xml_id)

                st.markdown("</div>", unsafe_allow_html=True)

            if len(results) > 100:
                st.caption("Showing first 100 results. Refine your search.")

    elif submitted:
        st.info("Please enter a keyword to begin searching.")

    else:
        st.markdown("""
        <div class="leaf-stage">
            <div style="font-size:42px;">📚</div>
            <h3 style="color:#214b36;">Welcome to AYURSUTRA AI</h3>
            <p>Search a keyword to explore classical Ayurveda passages and available Hindi meanings.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="footer">
        AYURSUTRA AI · Research Prototype · Textual verification pending
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
    
