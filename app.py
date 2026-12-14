import streamlit as st
import pandas as pd
import json
from pathlib import Path
from streamlit_mic_recorder import speech_to_text

# =====================================================
# AYURSUTRA AI | CLASSICAL AYURVEDA KNOWLEDGE SEARCH
# =====================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).parent

# -------------------- THEME --------------------

st.markdown("""
<style>
.stApp {
    background: #EAF3E7;
    color: #17291E;
}
[data-testid="stHeader"] {
    background: #EAF3E7;
}
[data-testid="stAppViewContainer"] {
    background: #EAF3E7;
}
section[data-testid="stSidebar"] {
    background: #D7E8D3;
}
section[data-testid="stSidebar"] * {
    color: #173D29 !important;
}
.hero {
    background: linear-gradient(120deg,#103D2B,#28764B);
    padding: 30px 26px;
    border-radius: 20px;
    margin-bottom: 22px;
    box-shadow: 0 5px 18px rgba(20,60,35,0.12);
}
.hero h1 {
    color: #FFFFFF !important;
    font-size: 36px;
    font-weight: 800;
    margin: 0;
}
.hero p {
    color: #E8F5E9 !important;
    font-size: 15px;
    margin: 8px 0 0;
}
h1, h2, h3, h4 {
    color: #174D35 !important;
}
p, label, li, .stMarkdown {
    color: #17291E;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border: 1px solid #B9D4B7;
    border-radius: 16px;
}
.stTextInput input {
    background: #FFFFFF !important;
    color: #17291E !important;
    border: 1px solid #7CA486 !important;
    border-radius: 10px;
}
.stSelectbox div[data-baseweb="select"] {
    background: #FFFFFF;
    color: #17291E;
    border-radius: 10px;
}
.stButton button {
    background: #1E6844;
    color: #FFFFFF !important;
    border-radius: 10px;
    border: none;
    font-weight: 600;
}
.stButton button:hover {
    background: #12472E;
    border: none;
}
div[data-testid="stAlert"] {
    border-radius: 12px;
}
.result-heading {
    color: #174D35;
    font-size: 19px;
    font-weight: 750;
}
.sanskrit-text {
    background: #F1F7EF;
    color: #17291E;
    border-left: 4px solid #398052;
    border-radius: 8px;
    padding: 15px;
    font-size: 18px;
    line-height: 1.9;
    white-space: pre-wrap;
}
.meaning-text {
    background: #F8FAF6;
    color: #26382B;
    border-left: 4px solid #91A978;
    border-radius: 8px;
    padding: 14px;
    font-size: 16px;
    line-height: 1.8;
    white-space: pre-wrap;
}
.footer {
    color: #47634E;
    text-align: center;
    font-size: 13px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)


# -------------------- DATA LOADING --------------------

@st.cache_data
def load_data():
    csv_path = BASE_DIR / "ayusutra_search_corpus_v7_hindi_meaning.csv"

    if not csv_path.exists():
        raise FileNotFoundError(
            "Corpus file missing: ayusutra_search_corpus_v7_hindi_meaning.csv"
        )

    return pd.read_csv(
        csv_path,
        encoding="utf-8",
        low_memory=False
    )


@st.cache_data
def load_dictionary():
    dictionary_path = (
        BASE_DIR / "data" / "processed" /
        "ayusutra_multilingual_dictionary_v1.json"
    )

    if not dictionary_path.exists():
        return {}

    try:
        with open(dictionary_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


try:
    df = load_data()
    dictionary = load_dictionary()
except Exception as error:
    st.error(f"Data loading error: {error}")
    st.stop()


# -------------------- HELPER FUNCTIONS --------------------

def clean(value, default="Not available"):
    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    value = str(value).strip()

    if not value or value.lower() == "nan":
        return default

    return value


def get_synonyms(query):
    matched = []
    q = query.casefold()

    if not isinstance(dictionary, dict):
        return matched

    for concept, synonyms in dictionary.items():

        if isinstance(synonyms, str):
            synonyms = [synonyms]

        if not isinstance(synonyms, list):
            continue

        values = [str(concept)] + [str(x) for x in synonyms]

        if any(value.casefold() == q for value in values):
            matched.extend(values)

    return list(dict.fromkeys(matched))


def show_result(row, number):

    grantha = clean(row.get("grantha"))
    sthana = clean(row.get("sthana"))
    adhyaya = clean(row.get("adhyaya_name"))
    adhyaya_number = clean(row.get("adhyaya_number"))
    shloka = clean(row.get("shloka_number"))
    original = clean(row.get("original_text"))
    meaning = clean(
        row.get("hindi_meaning"),
        "Hindi meaning is not available in the current dataset."
    )

    with st.container(border=True):

        st.markdown(
            f'<div class="result-heading">🌿 {number}. {grantha}</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"**Sthana:** {sthana}  |  "
            f"**Adhyaya:** {adhyaya}  |  "
            f"**Adhyaya No.:** {adhyaya_number}"
        )

        st.markdown(f"**Shloka / Reference:** {shloka}")

        st.divider()

        st.markdown("#### 📜 Original Sanskrit Text")

        st.markdown(
            f'<div class="sanskrit-text">{original}</div>',
            unsafe_allow_html=True
        )

        st.markdown("#### 🇮🇳 Hindi Meaning")

        st.markdown(
            f'<div class="meaning-text">{meaning}</div>',
            unsafe_allow_html=True
        )

        with st.expander("🔎 Source and verification details"):

            st.write(
                "**Verification status:**",
                clean(row.get("verification_status"))
            )

            st.write(
                "**Record type:**",
                clean(row.get("record_type"))
            )

            st.write(
                "**Record ID:**",
                clean(row.get("record_id"))
            )

            st.write(
                "**Source XML ID:**",
                clean(row.get("source_xml_id"))
            )

            st.write(
                "**Hindi meaning source:**",
                clean(row.get("hindi_meaning_source"))
            )

            st.write(
                "**Hindi review status:**",
                clean(row.get("hindi_meaning_review_status"))
            )

            source = clean(row.get("source_url"), "")

            if source.startswith("https://") or source.startswith("http://"):
                st.markdown(f"[Open original source]({source})")


# -------------------- HEADER --------------------

st.markdown("""
<div class="hero">
    <h1>🌿 AYURSUTRA AI</h1>
    <p>Classical Ayurveda Knowledge Search Platform</p>
    <p>Sanskrit Literature • Hindi Meanings • Grantha References</p>
</div>
""", unsafe_allow_html=True)


# -------------------- SIDEBAR --------------------

with st.sidebar:

    st.markdown("## 🌿 AYURSUTRA AI")

    st.write(
        "Explore classical Ayurveda literature through "
        "a searchable digital knowledge collection."
    )

    st.divider()

    st.markdown("### 📚 Corpus Statistics")

    st.metric("Total Records", f"{len(df):,}")

    if "grantha" in df.columns:
        st.metric(
            "Represented Granthas",
            int(df["grantha"].nunique())
        )

    st.divider()

    st.caption(
        "Research prototype. Textual verification and "
        "scholarly review are ongoing."
    )


# -------------------- SEARCH INTERFACE --------------------

st.markdown("### 🔎 Search Classical Ayurveda")

left, right = st.columns([7, 2])

with right:
    voice_text = speech_to_text(
        language="hi-IN",
        start_prompt="🎙️ Start Voice Search",
        stop_prompt="⏹️ Stop Recording",
        just_once=True,
        use_container_width=True,
        key="voice_search"
    )

with left:
    query = st.text_input(
        "Enter your search keyword",
        value=voice_text or "",
        placeholder="ज्वर, वात, पित्त, jvara, fever, vamana..."
    )


# -------------------- GRANTHA FILTER --------------------

if "grantha" not in df.columns:
    st.error("Grantha column is missing from the corpus.")
    st.stop()

grantha_list = sorted(
    df["grantha"].dropna().astype(str).unique().tolist()
)

selected_grantha = st.selectbox(
    "📖 Filter by Grantha",
    ["All Granthas"] + grantha_list
)


# -------------------- SEARCH ENGINE --------------------

if query.strip():

    q = query.strip().casefold()

    synonyms = get_synonyms(query)

    terms = list(dict.fromkeys(
        [q] + [str(item).casefold() for item in synonyms]
    ))

    search_columns = [
        "original_text",
        "hindi_meaning",
        "grantha",
        "sthana",
        "adhyaya_name",
        "adhyaya_number",
        "shloka_number"
    ]

    available_columns = [
        col for col in search_columns if col in df.columns
    ]

    search_text = pd.Series("", index=df.index, dtype="object")

    for col in available_columns:
        search_text = (
            search_text + " " +
            df[col].fillna("").astype(str)
        )

    mask = search_text.str.casefold().apply(
        lambda text: any(term in text for term in terms)
    )

    if selected_grantha != "All Granthas":
        mask = mask & (
            df["grantha"].astype(str) == selected_grantha
        )

    results = df.loc[mask]

    st.divider()
    st.markdown("## 📑 Search Results")

    st.success(
        f"Found {len(results):,} matching passages"
    )

    if results.empty:

        st.warning(
            "No matching passage found. Try another spelling "
            "or search in Devanagari."
        )

    else:

        st.caption(
            "Showing up to 100 results. Open source details "
            "to inspect verification information."
        )

        for number, (_, row) in enumerate(
            results.head(100).iterrows(),
            start=1
        ):
            show_result(row, number)


# -------------------- HOME SCREEN --------------------

else:

    st.divider()

    st.markdown("## 📚 Welcome to the Grantha Library")

    st.write(
        "Search classical Ayurveda literature using Sanskrit, "
        "Hindi or English keywords."
    )

    st.info(
        "Example searches: ज्वर, jvara, वात, पित्त, "
        "kapha, fever, vamana."
    )

    if "grantha" in df.columns:
        st.markdown("### Available Granthas")

        for grantha in grantha_list:
            st.write(f"📖 {grantha}")


# -------------------- DISCLAIMER --------------------

st.divider()

st.warning(
    "Educational and research use only. Search results are "
    "not a diagnosis or prescription. Consult a qualified "
    "Ayurveda physician for medical advice."
)

st.markdown("""
<div class="footer">
    AYURSUTRA AI • Classical Ayurveda Knowledge Search • Research Prototype
</div>
""", unsafe_allow_html=True)
