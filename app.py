import streamlit as st
from streamlit_mic_recorder import speech_to_text
import pandas as pd
import json
from pathlib import Path

# --------------------------------------------------
# AYURSUTRA AI - CLASSICAL AYURVEDA KNOWLEDGE SEARCH
# --------------------------------------------------

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide"
)

BASE_DIR = Path(__file__).parent

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(160deg,#f3f8ef,#ffffff 55%,#e9f2e7);
}
section[data-testid="stSidebar"] {
    background: #e5efe2;
}
.hero {
    background: linear-gradient(120deg,#123d2c,#26734b);
    padding: 30px 24px;
    border-radius: 20px;
    color: white;
    margin-bottom: 22px;
}
.hero h1 {
    color: white;
    font-size: 34px;
    margin: 0;
}
.hero p {
    color: #e0f0df;
    margin: 8px 0 0;
    font-size: 15px;
}
.result-card {
    background: white;
    padding: 18px;
    border: 1px solid #d7e5d5;
    border-radius: 14px;
    margin-bottom: 14px;
}
</style>
""", unsafe_allow_html=True)


# ---------------- LOAD DATA ----------------

@st.cache_data
def load_data():

    csv_path = (
        BASE_DIR /
        "ayusutra_search_corpus_v7_hindi_meaning.csv"
    )

    if not csv_path.exists():
        raise FileNotFoundError(
            "V7 corpus CSV file not found."
        )

    data = pd.read_csv(
        csv_path,
        encoding="utf-8",
        low_memory=False
    )

    return data


@st.cache_data
def load_dictionary():

    dictionary_path = (
        BASE_DIR /
        "data" /
        "processed" /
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

except Exception as e:
    st.error(f"Data loading error: {e}")
    st.stop()


# ---------------- HELPERS ----------------

def safe_text(value, default="Not available"):

    if pd.isna(value):
        return default

    value = str(value).strip()

    if not value or value.lower() == "nan":
        return default

    return value


def get_synonyms(query):

    matched = []

    q = query.casefold()

    for concept, synonyms in dictionary.items():

        if isinstance(synonyms, str):
            synonyms = [synonyms]

        if not isinstance(synonyms, list):
            continue

        values = [str(concept)] + [
            str(x) for x in synonyms
        ]

        for value in values:

            if value.casefold() == q:
                matched.extend(values)
                break

    return list(dict.fromkeys(matched))


def display_result(row, number):

    grantha = safe_text(row.get("grantha"))
    sthana = safe_text(row.get("sthana"))
    adhyaya = safe_text(row.get("adhyaya_name"))
    adhyaya_number = safe_text(row.get("adhyaya_number"))
    shloka = safe_text(row.get("shloka_number"))
    original = safe_text(row.get("original_text"))
    meaning = safe_text(row.get("hindi_meaning"), "Hindi meaning not available")
    status = safe_text(row.get("verification_status"))
    record_type = safe_text(row.get("record_type"))
    source = safe_text(row.get("source_url"), "")

    with st.container(border=True):

        st.markdown(
            f"### 🌿 {number}. {grantha}"
        )

        st.markdown(
            f"**Sthana:** {sthana}  |  "
            f"**Adhyaya:** {adhyaya}  |  "
            f"**Adhyaya No.:** {adhyaya_number}"
        )

        st.markdown(
            f"**Shloka / Reference:** {shloka}"
        )

        st.divider()

        st.markdown("#### 📜 Original Sanskrit Text")
        st.write(original)

        st.markdown("#### 🇮🇳 Hindi Meaning")
        st.write(meaning)

        with st.expander("Research and verification details"):

            st.write("**Verification status:**", status)
            st.write("**Record type:**", record_type)

            st.write(
                "**Source XML ID:**",
                safe_text(row.get("source_xml_id"))
            )

            st.write(
                "**Record ID:**",
                safe_text(row.get("record_id"))
            )

            st.write(
                "**Hindi meaning source:**",
                safe_text(row.get("hindi_meaning_source"))
            )

            st.write(
                "**Hindi review status:**",
                safe_text(row.get("hindi_meaning_review_status"))
            )

            if source.startswith("http"):
                st.markdown(f"[Open original source]({source})")


# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
    <h1>🌿 AYURSUTRA AI</h1>
    <p>
        Classical Ayurveda Knowledge Search Platform
    </p>
    <p>
        Explore Sanskrit Texts • Hindi Meanings • Source References
    </p>
</div>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.title("🌿 AYURSUTRA AI")

    st.markdown("### About")

    st.write(
        "A research prototype for searching "
        "classical Ayurveda literature."
    )

    st.divider()

    st.markdown("### Corpus Information")

    st.write("Total records:", f"{len(df):,}")

    if "grantha" in df.columns:
        st.write(
            "Grantha represented:",
            df["grantha"].nunique()
        )

    st.caption(
        "Research prototype. Textual and scholarly "
        "verification is ongoing."
    )


# ---------------- SEARCH ----------------

left, right = st.columns([7, 2])

with right:

    voice_text = speech_to_text(
        language="hi-IN",
        start_prompt="🎙️ Start Voice Search",
        stop_prompt="⏹️ Stop",
        just_once=True,
        use_container_width=True,
        key="voice_search"
    )

with left:

    query = st.text_input(
        "🔎 Search Ayurvedic Knowledge",
        value=voice_text or "",
        placeholder="ज्वर, वात, jvara, fever, vamana..."
    )


# ---------------- FILTER ----------------

if "grantha" not in df.columns:
    st.error("Grantha column missing in corpus.")
    st.stop()

grantha_list = (
    df["grantha"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

grantha_list = sorted(grantha_list)

selected_grantha = st.selectbox(
    "📚 Select Grantha",
    ["All Granthas"] + grantha_list
)


# ---------------- SEARCH ENGINE ----------------

if query.strip():

    q = query.strip().casefold()

    synonyms = get_synonyms(query)

    terms = list(dict.fromkeys(
        [q] + [str(x).casefold() for x in synonyms]
    ))

    searchable_columns = [
        "original_text",
        "hindi_meaning",
        "grantha",
        "sthana",
        "adhyaya_name",
        "adhyaya_number",
        "shloka_number"
    ]

    available_columns = [
        col for col in searchable_columns
        if col in df.columns
    ]

    search_text = pd.Series(
        "",
        index=df.index,
        dtype="object"
    )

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

    st.markdown("## 🔍 Search Results")

    st.success(
        f"Found {len(results):,} matching passages"
    )

    if len(results) == 0:

        st.warning(
            "No matching passage found. "
            "Try another keyword or spelling."
        )

    else:

        st.caption(
            "Showing up to 100 matching passages."
        )

        for number, (_, row) in enumerate(
            results.head(100).iterrows(),
            start=1
        ):

            display_result(row, number)


# ---------------- WELCOME SCREEN ----------------

else:

    st.markdown("## 📚 Welcome to the Grantha Library")

    st.write(
        "Search classical Ayurveda literature "
        "using Sanskrit, Hindi or English keywords."
    )

    st.info(
        "Try searching: jvara, fever, वात, "
        "pitta, kapha or vamana."
    )


# ---------------- DISCLAIMER ----------------

st.divider()

st.caption(
    "AYURSUTRA AI | Research Prototype | "
    "Classical text search and retrieval platform."
)

st.warning(
    "This platform is for educational and research "
    "purposes. Search results are not a diagnosis "
    "or prescription. Consult a qualified "
    "Ayurveda physician for medical advice."
)

st.caption(
    "Textual authenticity, translations and "
    "scholarly interpretation require independent review."
)
