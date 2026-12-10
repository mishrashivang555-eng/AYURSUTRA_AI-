import time
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CORPUS_FILE = "ayusutra_search_corpus_v4_charak_corrected.csv"


def inject_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Serif+Devanagari:wght@400;500;600;700&display=swap');

        :root {
            --forest: #173f32;
            --forest-2: #245b45;
            --sage: #e8f0e7;
            --cream: #fbfaf5;
            --gold: #c5a66a;
            --ink: #20352c;
            --muted: #6f7d73;
        }

        .stApp {
            background:
                radial-gradient(circle at 8% 5%, rgba(197,166,106,.13), transparent 24rem),
                linear-gradient(160deg, #f3f7ef 0%, #fffefa 48%, #edf3e9 100%);
            color: var(--ink);
            font-family: 'DM Sans', sans-serif;
        }
        [data-testid="stHeader"] {background: rgba(255,255,255,0);}
        .block-container {max-width: 1120px; padding-top: 1.5rem; padding-bottom: 3rem;}
        .hero {
            position: relative; overflow: hidden;
            background: linear-gradient(118deg, #12382c 0%, #1e5942 58%, #2c7050 100%);
            border: 1px solid rgba(255,255,255,.15);
            border-radius: 26px; padding: 34px 32px; color: #fff;
            box-shadow: 0 18px 45px rgba(22,63,48,.16);
        }
        .hero:after {
            content: "✦"; position: absolute; right: 7%; top: 4px;
            color: rgba(230,211,164,.22); font-size: 150px; line-height: 1;
        }
        .eyebrow {
            color: #e2d0a4; letter-spacing: .19em; text-transform: uppercase;
            font-size: 11px; font-weight: 700; margin-bottom: 12px;
        }
        .hero h1 {color:#fff; font-size: clamp(30px, 5vw, 46px); line-height:1.1; margin:0; font-weight:700;}
        .hero p {color:#e1eee4; font-size:15px; margin:12px 0 0; max-width:650px;}
        .hero-tag {
            display:inline-block; margin-top:20px; padding:7px 12px;
            border:1px solid rgba(231,215,174,.45); border-radius:30px;
            color:#f0dfb6; font-size:11px; letter-spacing:.06em;
        }
        .section-kicker {color:#718276; font-size:11px; font-weight:700; letter-spacing:.15em; text-transform:uppercase; margin:24px 0 8px;}
        .search-panel {
            background:rgba(255,255,255,.82); border:1px solid #e2e9df;
            border-radius:22px; padding:20px 20px 12px;
            box-shadow:0 10px 30px rgba(36,73,52,.06);
        }
        div[data-testid="stTextInput"] input {
            border-radius:13px; border:1px solid #dce6da; min-height:48px;
            background:#fff; font-size:16px;
        }
        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
            border-radius:13px; border-color:#dce6da; min-height:48px;
        }
        .stButton > button, div[data-testid="stFormSubmitButton"] > button {
            background:linear-gradient(120deg,#194633,#2b7050); color:white;
            border:0; border-radius:13px; min-height:47px; font-weight:700;
            width:100%; box-shadow:0 7px 18px rgba(25,70,51,.16);
        }
        .stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
            color:white; border:0; background:linear-gradient(120deg,#12382c,#245b45);
        }
        .result-topline {
            display:flex; align-items:center; justify-content:space-between;
            gap:12px; flex-wrap:wrap; margin:22px 0 12px;
        }
        .result-count {
            color:#315d43; background:#e8f1e7; border:1px solid #d6e5d5;
            border-radius:30px; padding:7px 12px; font-size:12px; font-weight:700;
        }
        .result-card {
            background:rgba(255,255,255,.94); border:1px solid #e1e9df;
            border-radius:19px; padding:19px 20px; margin:12px 0;
            box-shadow:0 8px 24px rgba(35,66,48,.055);
        }
        .grantha-label {color:#245b45; font-size:14px; font-weight:700; margin-bottom:8px;}
        .reference {
            display:inline-block; background:#f5f0e4; color:#745b2e;
            border:1px solid #eadfc6; padding:7px 11px; border-radius:9px;
            font-size:12px; font-weight:700; margin:2px 0 11px;
        }
        .chapter-name {color:#738076; font-size:12px; margin:0 0 12px;}
        .sanskrit {
            color:#263a30; font-family:'Noto Serif Devanagari',serif;
            font-size:18px; line-height:1.9; white-space:pre-wrap;
            overflow-wrap:anywhere;
        }
        .metadata {color:#879188; font-size:11px; margin-top:12px;}
        .leaf-stage {
            min-height:205px; display:flex; flex-direction:column;
            align-items:center; justify-content:center; text-align:center;
            background:rgba(255,255,255,.65); border:1px solid #e3ebdf;
            border-radius:20px; margin:20px 0; padding:18px;
        }
        .leaf {
            font-size:62px; display:inline-block;
            animation: leafFloat 1.15s ease-in-out infinite;
            filter: drop-shadow(0 8px 9px rgba(35,91,61,.15));
        }
        .leaf-caption {color:#285a40; font-weight:700; margin-top:12px; font-size:14px;}
        .leaf-sub {color:#839086; font-size:11px; margin-top:5px;}
        @keyframes leafFloat {
            0%,100% {transform:translateY(2px) rotate(-13deg) scale(.96);}
            50% {transform:translateY(-13px) rotate(13deg) scale(1.08);}
        }
        .welcome {
            text-align:center; background:rgba(255,255,255,.68);
            border:1px solid #e3ebdf; border-radius:22px; padding:30px 18px;
            margin-top:20px;
        }
        .welcome-icon {font-size:40px;}
        .welcome h3 {color:#214b36; margin:8px 0;}
        .welcome p {color:#758278; font-size:13px; margin:0;}
        .footer {
            text-align:center; color:#89948a; font-size:11px;
            border-top:1px solid #e4ebe1; margin-top:35px; padding-top:18px;
        }
        @media (max-width: 640px) {
            .block-container {padding:1rem .8rem 2rem;}
            .hero {padding:25px 20px; border-radius:21px;}
            .hero:after {font-size:100px; right:2%;}
            .search-panel {padding:14px 13px 7px;}
            .result-card {padding:15px 14px;}
            .sanskrit {font-size:17px;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_data():
    path = Path(__file__).parent / CORPUS_FILE
    if not path.exists():
        return None, str(path)
    data = pd.read_csv(path)
    return data, str(path)


def safe_number(value):
    if pd.isna(value):
        return None
    try:
        return str(int(float(value)))
    except (ValueError, TypeError):
        return str(value).strip()


def format_sthana(value):
    if pd.isna(value):
        return ""
    raw = str(value).strip()
    aliases = {
        "Sutra Sthana": "Sutrasthana",
        "Indriya Sthana": "Indriyasthana",
        "Nidana Sthana": "Nidanasthana",
        "Sharira Sthana": "Sharirasthana",
        "Chikitsa Sthana": "Chikitsasthana",
        "Kalpa Sthana": "Kalpasthana",
        "Uttara Sthana": "Uttaratantra",
    }
    return aliases.get(raw, raw)


def make_reference(row):
    grantha = str(row.get("grantha", "Unknown"))
    sthana = format_sthana(row.get("sthana", ""))
    adhyaya = safe_number(row.get("adhyaya_number"))
    shloka = safe_number(row.get("shloka_number"))

    if adhyaya and shloka:
        number = f"{adhyaya}/{shloka}"
    elif adhyaya:
        number = f"Adhyaya {adhyaya}"
    else:
        number = "Reference unavailable"

    pieces = [grantha]
    if sthana:
        pieces.append(sthana)
    pieces.append(number)
    return " — ".join(pieces)


def main():
    inject_styles()
    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">Classical Ayurveda • Digital Knowledge</div>
            <h1>🌿 AYURSUTRA AI</h1>
            <p>Explore the wisdom of classical Ayurveda granthas through a focused Sanskrit text search experience.</p>
            <span class="hero-tag">GRANTHA LIBRARY · RESEARCH PROTOTYPE</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    data, data_path = load_data()
    if data is None:
        st.error(f"Corpus file not found: {CORPUS_FILE}")
        st.info("Please keep the corpus CSV in the same folder as app.py.")
        st.stop()

    required = {"grantha", "original_text"}
    missing = required.difference(data.columns)
    if missing:
        st.error("Corpus is missing required columns: " + ", ".join(sorted(missing)))
        st.stop()

    st.markdown('<div class="section-kicker">Discover the grantha library</div>', unsafe_allow_html=True)
    st.markdown('<div class="search-panel">', unsafe_allow_html=True)

    with st.form("ayusutra_search_form", clear_on_submit=False):
        query_col, grantha_col = st.columns([2.2, 1])
        with query_col:
            query = st.text_input(
                "Search Sanskrit / Hindi / English",
                placeholder="Try: वमन, पित्त, वात, agni...",
            )
        with grantha_col:
            granthas = ["All Granthas"] + sorted(data["grantha"].dropna().astype(str).unique().tolist())
            selected = st.selectbox("Choose Grantha", granthas)
        submitted = st.form_submit_button("🍃  Search Ayurveda Wisdom")

    st.markdown("</div>", unsafe_allow_html=True)

    if submitted and query.strip():
        stage = st.empty()
        stage.markdown(
            """
            <div class="leaf-stage">
                <div class="leaf">🍃</div>
                <div class="leaf-caption">Searching Ancient Ayurveda Wisdom...</div>
                <div class="leaf-sub">Exploring the selected grantha passages</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        time.sleep(1.25)
        stage.empty()

        matched = data["original_text"].fillna("").astype(str).str.contains(
            query.strip(), case=False, regex=False
        )
        if selected != "All Granthas":
            matched = matched & data["grantha"].astype(str).eq(selected)
        results = data.loc[matched]

        st.markdown(
            f'<div class="result-topline"><h3 style="color:#214b36;margin:0;">Search Results</h3>'
            f'<span class="result-count">{len(results):,} passages found</span></div>',
            unsafe_allow_html=True,
        )

        if results.empty:
            st.warning("No matching passage found. Try another spelling or keyword.")
        else:
            for _, row in results.head(100).iterrows():
                grantha = str(row.get("grantha", "Unknown"))
                reference = make_reference(row)
                chapter = row.get("adhyaya_name", "")
                text_value = row.get("original_text", "")
                xml_id = row.get("chapter_xml_id", "")
                if pd.isna(chapter):
                    chapter = ""
                if pd.isna(xml_id):
                    xml_id = ""

                st.markdown(
                    f"""
                    <div class="result-card">
                        <div class="grantha-label">🌿 {grantha}</div>
                        <div class="reference">📖 {reference}</div>
                        <div class="chapter-name">{str(chapter)}</div>
                        <div class="sanskrit">{str(text_value)}</div>
                        <div class="metadata">Chapter XML ID: {str(xml_id) if str(xml_id).strip() else "Not available"}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if len(results) > 100:
                st.caption("Showing the first 100 passages. Refine your search to narrow the results.")

    elif submitted:
        st.info("Please enter a keyword to begin searching.")
    else:
        st.markdown(
            """
            <div class="welcome">
                <div class="welcome-icon">📚</div>
                <h3>Welcome to the Grantha Library</h3>
                <p>Enter a keyword above to explore passages from the available Ayurveda texts.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="footer">
            AYURSUTRA AI · Research Prototype · Textual verification and completeness review pending
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
    
