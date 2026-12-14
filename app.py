import streamlit as st
import pandas as pd
import requests
import os
import re
from pathlib import Path

# ==========================================
# AYURSUTRA AI - CLASSICAL KNOWLEDGE SEARCH
# ==========================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- DESIGN ----------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #063b2b, #08734c);
}
.block-container {
    padding-top: 1.5rem;
    max-width: 1250px;
}
.main-title {
    color: white;
    text-align: center;
    font-size: 42px;
    font-weight: 800;
}
.subtitle {
    color: #e1f5e9;
    text-align: center;
    font-size: 17px;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
}
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #075c3d !important;
}
.result-card {
    background: #ffffff;
    color: #17251d;
    padding: 20px;
    border-radius: 13px;
    margin: 14px 0;
    border-left: 6px solid #16a36a;
}
.result-card h4 {
    color: #075c3d;
    margin-bottom: 10px;
}
.result-card p {
    color: #17251d;
    line-height: 1.65;
}
.small-note {
    color: #e6fff0;
    font-size: 13px;
}
section[data-testid="stSidebar"] {
    background: #f1fff6;
}
</style>
""", unsafe_allow_html=True)

# ---------- DATA SOURCES ----------
V8_URL = (
    "https://raw.githubusercontent.com/"
    "mishrashivang555-eng/AYURSUTRA_AI-/"
    "main/ayusutra_search_corpus_v8_8_granthas.csv"
)

V7_URL = (
    "https://raw.githubusercontent.com/"
    "mishrashivang555-eng/AYURSUTRA_AI-/"
    "main/ayusutra_search_corpus_v7_hindi_meaning.csv"
)

LOCAL_FILES = [
    "ayusutra_search_corpus_v8_8_granthas.csv",
    "data/processed/ayusutra_search_corpus_v8_8_granthas.csv",
    "ayusutra_search_corpus_v7_hindi_meaning.csv",
    "data/processed/ayusutra_search_corpus_v7_hindi_meaning.csv"
]

# ---------- HELPERS ----------
def find_column(df, possible_names):
    lower_map = {str(c).lower().strip(): c for c in df.columns}
    for name in possible_names:
        if name.lower() in lower_map:
            return lower_map[name.lower()]
    return None


def safe_text(row, col):
    if not col:
        return ""
    value = row.get(col, "")
    if pd.isna(value):
        return ""
    return str(value).strip()


@st.cache_data(show_spinner=False)
def load_corpus():
    # 1. Local V8/V7 files
    for file_path in LOCAL_FILES:
        if Path(file_path).exists():
            try:
                df = pd.read_csv(file_path, low_memory=False)
                if not df.empty:
                    return df, file_path
            except Exception:
                pass

    # 2. GitHub V8 first, V7 fallback
    for url, label in [(V8_URL, "GitHub V8"), (V7_URL, "GitHub V7 fallback")]:
        try:
            df = pd.read_csv(url, low_memory=False)
            if not df.empty:
                return df, label
        except Exception:
            continue

    return pd.DataFrame(), "No corpus found"


def make_search_text(df):
    cols = [
        "grantha", "sthana", "khanda_name", "varga_name",
        "adhyaya", "adhyaya_name", "adhyaya_number",
        "shloka_number", "original_text", "hindi_meaning",
        "english_meaning", "translation", "source",
        "record_type", "verification_status"
    ]
    available = [c for c in cols if c in df.columns]

    if not available:
        available = list(df.columns)

    return df[available].fillna("").astype(str).agg(
        " ".join, axis=1
    ).str.lower()


# ---------- LOAD ----------
df, source_used = load_corpus()

st.markdown(
    '<div class="main-title">🌿 AYURSUTRA AI</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="subtitle">Classical Ayurveda Knowledge Search & Research Assistant</div>',
    unsafe_allow_html=True
)

if df.empty:
    st.error("Corpus load nahi ho paya. GitHub par V8 CSV upload check karein.")
    st.info("Expected file: ayusutra_search_corpus_v8_8_granthas.csv")
    st.stop()

# ---------- COLUMN MAPPING ----------
grantha_col = find_column(df, ["grantha"])
original_col = find_column(df, ["original_text", "mula_text", "text"])
hindi_col = find_column(df, ["hindi_meaning", "hindi_translation"])
english_col = find_column(df, ["english_meaning", "english_translation"])
sthana_col = find_column(df, ["sthana", "khanda_name"])
adhyaya_col = find_column(df, ["adhyaya", "adhyaya_name", "adhyaya_number"])
number_col = find_column(df, ["shloka_number", "verse_number"])
source_col = find_column(df, ["source", "source_reference", "source_url"])
status_col = find_column(df, ["verification_status"])
record_col = find_column(df, ["record_type", "record_level"])

if not grantha_col:
    st.error("Dataset mein grantha column nahi mila.")
    st.write("Available columns:", list(df.columns))
    st.stop()

# ---------- NORMALIZE ----------
df[grantha_col] = df[grantha_col].fillna("Unknown").astype(str)

if original_col:
    df[original_col] = df[original_col].fillna("").astype(str)

df["_search_text"] = make_search_text(df)

# ---------- METRICS ----------
m1, m2, m3 = st.columns(3)
m1.metric("Total Records", f"{len(df):,}")
m2.metric("Total Granthas", df[grantha_col].nunique())
m3.metric("Corpus Version", "V8" if "V8" in source_used else "V7")

st.caption(f"Loaded from: {source_used}")

# ---------- SIDEBAR ----------
st.sidebar.title("🌿 Search Filters")

grantha_list = sorted(df[grantha_col].dropna().unique().tolist())

selected_grantha = st.sidebar.selectbox(
    "Select Grantha",
    ["All Granthas"] + grantha_list
)

selected_status = "All Statuses"
if status_col:
    statuses = sorted(df[status_col].dropna().astype(str).unique())
    selected_status = st.sidebar.selectbox(
        "Verification Status",
        ["All Statuses"] + statuses
    )

st.sidebar.markdown("---")
st.sidebar.caption("AYURSUTRA AI | Research Prototype")

# ---------- TABS ----------
tab1, tab2, tab3 = st.tabs([
    "🔎 Knowledge Search",
    "🧠 AI Research Assistant",
    "ℹ️ About Project"
])

# ---------- SEARCH TAB ----------
with tab1:
    st.subheader("Search Classical Ayurveda Texts")

    query = st.text_input(
        "Enter Sanskrit / Hindi / English keyword",
        placeholder="Example: jwara, agni, dosha, śriyaṃ"
    )

    filtered = df.copy()

    if selected_grantha != "All Granthas":
        filtered = filtered[
            filtered[grantha_col] == selected_grantha
        ]

    if status_col and selected_status != "All Statuses":
        filtered = filtered[
            filtered[status_col].astype(str) == selected_status
        ]

    if query.strip():
        words = [
            word.lower()
            for word in re.split(r"\s+", query.strip())
            if word
        ]

        mask = filtered["_search_text"].apply(
            lambda text: any(word in text for word in words)
        )
        results = filtered[mask]
    else:
        results = filtered.head(100)

    st.write(f"Results found: **{len(results):,}**")

    if len(results) > 0:
        for _, row in results.head(100).iterrows():
            grantha = safe_text(row, grantha_col)
            original = safe_text(row, original_col)
            hindi = safe_text(row, hindi_col)
            english = safe_text(row, english_col)
            sthana = safe_text(row, sthana_col)
            adhyaya = safe_text(row, adhyaya_col)
            number = safe_text(row, number_col)
            source = safe_text(row, source_col)
            status = safe_text(row, status_col)
            record_type = safe_text(row, record_col)

            st.markdown('<div class="result-card">', unsafe_allow_html=True)
            st.markdown(f"#### 🌿 {grantha}")

            if sthana:
                st.markdown(f"**Sthana / Khanda:** {sthana}")
            if adhyaya:
                st.markdown(f"**Adhyaya:** {adhyaya}")
            if number:
                st.markdown(f"**Text / Verse number:** {number}")

            if original:
                st.markdown("**Original Sanskrit Text**")
                st.write(original)

            if hindi:
                st.markdown("**Hindi Meaning**")
                st.write(hindi)
            else:
                st.caption("Hindi meaning: Not available in this record")

            if english:
                st.markdown("**English Meaning**")
                st.write(english)

            if record_type:
                st.caption(f"Record type: {record_type}")
            if status:
                st.caption(f"Verification: {status}")
            if source:
                st.caption(f"Source: {source}")

            st.markdown("</div>", unsafe_allow_html=True)

        csv_data = results.drop(columns=["_search_text"], errors="ignore")
        st.download_button(
            "⬇️ Download Search Results CSV",
            data=csv_data.to_csv(index=False).encode("utf-8-sig"),
            file_name="ayusutra_search_results.csv",
            mime="text/csv"
        )
    else:
        st.warning("No matching records found. Try another keyword.")

# ---------- AI RESEARCH ASSISTANT ----------
with tab2:
    st.subheader("🧠 AI Research Assistant")
    st.write(
        "Search ke basis par classical Ayurveda references retrieve karein. "
        "AI-generated explanation tabhi available hogi jab API configured ho."
    )

    research_question = st.text_area(
        "Enter your research question",
        placeholder="Example: Classical texts mein Agni ka varnan kya hai?"
    )

    if st.button("Find Research References", type="primary"):
        if not research_question.strip():
            st.warning("Pehle research question enter karein.")
        else:
            words = [
                w.lower()
                for w in re.split(r"\s+", research_question.strip())
                if len(w) > 1
            ]

            matches = df[
                df["_search_text"].apply(
                    lambda text: any(w in text for w in words)
                )
            ].head(5)

            st.markdown("### Retrieved Classical References")

            if matches.empty:
                st.warning("Relevant reference nahi mila.")
            else:
                for i, (_, row) in enumerate(matches.iterrows(), 1):
                    st.markdown(f"**Reference {i}: {safe_text(row, grantha_col)}**")
                    st.write(safe_text(row, original_col))
                    if hindi_col:
                        st.write(safe_text(row, hindi_col))
                    if status_col:
                        st.caption(
                            "Verification: " + safe_text(row, status_col)
                        )

            api_url = os.getenv("AYURPARAM_API_URL", "")
            api_key = os.getenv("AYURPARAM_API_KEY", "")

            if api_url and api_key and not matches.empty:
                context = "\n\n".join(
                    safe_text(row, grantha_col) + "\n" +
                    safe_text(row, original_col) + "\n" +
                    safe_text(row, hindi_col)
                    for _, row in matches.iterrows()
                )

                payload = {
                    "model": "ayurparam",
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are an Ayurveda research assistant. "
                                "Use only supplied references. "
                                "Mention uncertainty and do not give diagnosis "
                                "or prescriptions."
                            )
                        },
                        {
                            "role": "user",
                            "content": (
                                "Question: " + research_question +
                                "\n\nReferences:\n" + context
                            )
                        }
                    ],
                    "temperature": 0.2
                }

                try:
                    response = requests.post(
                        api_url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json"
                        },
                        json=payload,
                        timeout=90
                    )
                    response.raise_for_status()
                    answer = response.json()
                    st.markdown("### AI Research Response")
                    st.write(
                        answer["choices"][0]["message"]["content"]
                    )
                except Exception as e:
                    st.error(f"AI API response unavailable: {e}")
            else:
                st.info(
                    "Abhi app classical references retrieve kar raha hai. "
                    "Live AyurParam generation ke liye hosted API configure "
                    "karna abhi baaki hai."
                )

# ---------- ABOUT ----------
with tab3:
    st.subheader("About AYURSUTRA AI")

    st.markdown("""
    **AYURSUTRA AI** is a classical Ayurveda knowledge-search and research
    prototype designed to organize and retrieve references from traditional
    Ayurvedic texts.

    **Current corpus:** Eight granthas.

    - Charaka Samhita
    - Sushruta Samhita
    - Ashtanga Hridaya
    - Bhela Samhita
    - Kashyapa Samhita
    - Madhava Nidana
    - Bhavaprakasha
    - Sharangadhara Samhita

    **Research limitations**

    - Some translations are unavailable.
    - Some digitized passages are pending manual verification.
    - Bhavaprakasha coverage is partial.
    - Sharangadhara records are extracted text units pending review.
    - This prototype is for educational and research purposes only.
    - It is not intended for diagnosis, treatment or prescription.
    """)

    st.markdown("---")
    st.caption("AYURSUTRA AI | Classical Ayurveda Knowledge Search")
