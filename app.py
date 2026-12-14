import os
import re
import unicodedata
from io import BytesIO

import pandas as pd
import requests
import streamlit as st


# ==========================================================
# AYURSUTRA AI V10 - FINAL CPU VERSION
# V9 CORPUS + AYURPARAM + EVIDENCE RETRIEVAL
# ==========================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide"
)

REPO = (
    "https://raw.githubusercontent.com/"
    "mishrashivang555-eng/AYURSUTRA_AI-/main/"
)

V9_FILE = "ayusutra_search_corpus_v9_8_granthas.csv"
V8_FILE = "ayusutra_search_corpus_v8_8_granthas.csv"
MAP_FILE = "agni_grahani_query_mapping_v1.csv"


# ---------------------- DESIGN ----------------------------

st.markdown("""
<style>
.stApp {
    background: #edf5ed;
    color: #183b2b;
}
.block-container {
    max-width: 1250px;
    padding-top: 1.5rem;
}
.hero {
    background: linear-gradient(100deg, #174d35, #43845b);
    padding: 24px;
    border-radius: 14px;
    text-align: center;
    color: white;
    margin-bottom: 20px;
}
.hero h1 {
    color: white;
    margin: 0;
    font-size: 34px;
}
.hero p {
    color: #e5f5e9;
    margin: 8px 0 0;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #d4e5d6;
    padding: 12px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>🌿 AYURSUTRA AI</h1>
<p>Classical Ayurveda Knowledge Search & Research Assistant</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Educational research prototype for exploring "
    "classical Ayurveda texts using evidence retrieval "
    "and AI-assisted explanations."
)


# ---------------------- SETTINGS --------------------------

def setting(key, default=""):
    try:
        value = st.secrets.get(key, default)

        if value:
            return str(value)

        nested_keys = {
            "AYURPARAM_API_URL": "api_url",
            "AYURPARAM_MODEL": "model",
            "AYURPARAM_API_KEY": "api_key"
        }

        if key in nested_keys:
            section = st.secrets.get("ayurparam", {})
            value = section.get(nested_keys[key], default)

            if value:
                return str(value)

    except Exception:
        pass

    return os.getenv(key, default)


def normalize(value):
    value = unicodedata.normalize("NFC", str(value))
    return re.sub(r"\s+", " ", value).strip().lower()


def clean(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


# ---------------------- DATA LOADING ----------------------

def read_remote_csv(filename):
    url = REPO + filename

    response = requests.get(url, timeout=90)
    response.raise_for_status()

    return pd.read_csv(
        BytesIO(response.content),
        dtype=str
    ).fillna("")


@st.cache_data(show_spinner="Loading Ayurveda knowledge corpus...")
def load_corpus():
    errors = []

    for filename in [V9_FILE, V8_FILE]:
        try:
            data = read_remote_csv(filename)
            return data, filename
        except Exception as error:
            errors.append(f"{filename}: {error}")

    return pd.DataFrame(), " | ".join(errors)


@st.cache_data(show_spinner="Loading curated mapping...")
def load_mapping():
    try:
        return read_remote_csv(MAP_FILE), ""
    except Exception as error:
        return pd.DataFrame(), str(error)


df, corpus_source = load_corpus()
mapping_df, mapping_error = load_mapping()

if df.empty:
    st.error("Knowledge corpus load nahi hua.")
    st.code(str(corpus_source))
    st.stop()


# ---------------------- COLUMN DETECTION ------------------

def find_column(candidates):
    columns = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    for name in candidates:
        if name.lower() in columns:
            return columns[name.lower()]

    return None


grantha_col = find_column([
    "grantha", "granth", "text_name"
])

original_col = find_column([
    "original_text", "mula_text", "shloka", "text"
])

hindi_col = find_column([
    "hindi_meaning", "hindi_translation"
])

english_col = find_column([
    "english_meaning", "english_translation"
])

sthana_col = find_column([
    "sthana", "khanda", "section"
])

adhyaya_col = find_column([
    "adhyaya_name", "adhyaya", "chapter"
])

shloka_col = find_column([
    "shloka_number", "verse_number"
])

status_col = find_column([
    "verification_status", "review_status"
])

source_col = find_column([
    "source_xml_id", "source_reference", "source_id"
])

record_id_col = find_column([
    "record_id"
])

if grantha_col is None or original_col is None:
    st.error("Required grantha/original_text columns missing.")
    st.write(list(df.columns))
    st.stop()


def row_value(row, column):
    if column is None:
        return ""
    return clean(row.get(column, ""))


# ---------------------- DASHBOARD -------------------------

corpus_version = (
    "V9" if V9_FILE in str(corpus_source) else "V8"
)

st.success(f"Knowledge corpus loaded: {corpus_version}")

c1, c2, c3 = st.columns(3)

c1.metric("Total Records", f"{len(df):,}")
c2.metric("Total Granthas", df[grantha_col].nunique())
c3.metric("Corpus Version", corpus_version)


# ---------------------- SIDEBAR ----------------------------

st.sidebar.title("🌿 AYURSUTRA AI")
st.sidebar.caption("Classical Knowledge Database")

granthas = sorted(
    df[grantha_col].dropna().astype(str).unique().tolist()
)

selected_grantha = st.sidebar.selectbox(
    "Select Grantha",
    ["All Granthas"] + granthas
)

working_df = df.copy()

if selected_grantha != "All Granthas":
    working_df = working_df[
        working_df[grantha_col].astype(str) == selected_grantha
    ]

if status_col:
    statuses = sorted(
        working_df[status_col].dropna().astype(str).unique().tolist()
    )

    selected_status = st.sidebar.selectbox(
        "Verification Status",
        ["All Statuses"] + statuses
    )

    if selected_status != "All Statuses":
        working_df = working_df[
            working_df[status_col].astype(str) == selected_status
        ]

st.sidebar.metric("Filtered Records", f"{len(working_df):,}")

if st.sidebar.button("Refresh Corpus"):
    st.cache_data.clear()
    st.rerun()


# ---------------------- SEARCH -----------------------------

def search_corpus(query, data, limit=100):
    query = normalize(query)

    if not query:
        return data.iloc[0:0]

    columns = [
        grantha_col,
        original_col,
        hindi_col,
        english_col,
        sthana_col,
        adhyaya_col
    ]

    columns = [col for col in columns if col is not None]

    mask = pd.Series(False, index=data.index)

    for column in columns:
        mask |= data[column].astype(str).map(
            normalize
        ).str.contains(
            re.escape(query),
            regex=True,
            na=False
        )

    return data[mask].head(limit)


# ---------------------- EVIDENCE RETRIEVAL -----------------

def retrieve_context(question, data, limit=6):
    words = re.findall(r"\w+", normalize(question))

    words = [
        word for word in words
        if len(word) >= 3
    ]

    if not words:
        return data.iloc[0:0]

    columns = [
        original_col,
        hindi_col,
        english_col,
        adhyaya_col
    ]

    columns = [col for col in columns if col is not None]

    scores = pd.Series(0, index=data.index, dtype="int64")

    for word in words[:15]:
        for column in columns:
            matches = data[column].astype(str).map(
                normalize
            ).str.contains(
                re.escape(word),
                regex=True,
                na=False
            )

            scores += matches.astype(int)

    selected = data.loc[scores > 0].copy()

    if selected.empty:
        return selected

    selected["_score"] = scores[scores > 0]

    return selected.sort_values(
        "_score",
        ascending=False
    ).head(limit)


def dataframe_to_passages(data):
    passages = []

    for _, row in data.iterrows():
        passages.append({
            "grantha": row_value(row, grantha_col),
            "sthana": row_value(row, sthana_col),
            "adhyaya": row_value(row, adhyaya_col),
            "shloka": row_value(row, shloka_col),
            "record_id": row_value(row, record_id_col),
            "text": row_value(row, original_col),
            "hindi": row_value(row, hindi_col),
            "english": row_value(row, english_col),
            "status": row_value(row, status_col)
        })

    return passages


# ---------------------- CURATED TOPICS ---------------------

QUERY_ALIASES = {
    "manda agni": [
        "manda agni", "mandagni", "मन्दाग्नि", "मंदाग्नि"
    ],
    "vishamagni": [
        "vishamagni", "vishama agni", "विषमाग्नि"
    ],
    "tikshnagni": [
        "tikshnagni", "tikshna agni", "तीक्ष्णाग्नि"
    ],
    "grahani aur agni": [
        "grahani", "ग्रहणी"
    ],
    "agni deepana": [
        "agni deepana", "deepana", "दीपन", "अग्निदीपन"
    ],
    "dhatu pachan": [
        "dhatu pachan", "धातुपाक", "धातु पाक"
    ],
    "agni ka pachan": [
        "agni ka pachan", "digestion by agni", "पाचन क्रिया"
    ],
    "agni ke prakar": [
        "agni ke prakar", "types of agni", "अग्नि के प्रकार"
    ]
}


def identify_topic(question):
    question = normalize(question)

    for topic, aliases in QUERY_ALIASES.items():
        for alias in aliases:
            if normalize(alias) in question:
                return topic

    return None


def retrieve_curated(question):
    topic = identify_topic(question)

    if topic is None or mapping_df.empty:
        return None

    required = [
        "query_topic",
        "record_id",
        "grantha",
        "adhyaya_name",
        "shloka_number",
        "original_text"
    ]

    if not all(col in mapping_df.columns for col in required):
        return None

    selected = mapping_df[
        mapping_df["query_topic"].astype(str).map(normalize)
        == normalize(topic)
    ].drop_duplicates(subset=["record_id"])

    passages = []

    for _, row in selected.head(10).iterrows():
        passages.append({
            "grantha": clean(row.get("grantha", "")),
            "sthana": "",
            "adhyaya": clean(row.get("adhyaya_name", "")),
            "shloka": clean(row.get("shloka_number", "")),
            "record_id": clean(row.get("record_id", "")),
            "text": clean(row.get("original_text", "")),
            "hindi": "",
            "english": "",
            "status": clean(row.get("mapping_status", ""))
        })

    if not passages:
        return None

    return passages


# ---------------------- AYURPARAM API ----------------------

def ayurparam_generate(question, passages):
    api_url = setting("AYURPARAM_API_URL", "").strip()
    model = setting("AYURPARAM_MODEL", "ayurparam").strip()
    api_key = setting("AYURPARAM_API_KEY", "").strip()

    if not api_url:
        return None, "AyurParam API URL missing in Streamlit Secrets."

    if not passages:
        return None, "Relevant classical evidence nahi mila."

    evidence = []

    for index, passage in enumerate(passages[:6], 1):
        evidence.append(
            f"[{index}] Grantha: {passage.get('grantha', '')}\n"
            f"Sthana: {passage.get('sthana', '')}\n"
            f"Adhyaya: {passage.get('adhyaya', '')}\n"
            f"Shloka: {passage.get('shloka', '')}\n"
            f"Original text: {passage.get('text', '')}\n"
            f"Hindi meaning: {passage.get('hindi', '')}\n"
            f"English meaning: {passage.get('english', '')}"
        )

    prompt = f"""
You are an Ayurveda classical-text research assistant.

Answer in clear Hindi.
Use ONLY the supplied classical evidence.

Rules:
1. Do not invent Sanskrit verses or references.
2. Do not invent translations or quotations.
3. Do not invent dosage or treatment recommendations.
4. Mention the supplied Grantha and Adhyaya references.
5. If evidence is insufficient, clearly say so.
6. Separate source information from your explanation.
7. This is educational research, not personal medical advice.

QUESTION:
{question}

RETRIEVED CLASSICAL EVIDENCE:
{chr(10).join(evidence)}

Give a concise, evidence-based Hindi explanation.
"""

    headers = {
        "Content-Type": "application/json"
    }

    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        response = requests.post(
            api_url,
            headers=headers,
            json={
                "model": model,
                "prompt": prompt,
                "max_tokens": 500,
                "temperature": 0.1
            },
            timeout=120
        )

        response.raise_for_status()

        data = response.json()
        choices = data.get("choices", [])

        if not choices:
            return None, "AyurParam returned no choices."

        answer = choices[0].get("text", "").strip()

        if not answer:
            return None, "AyurParam returned an empty answer."

        return answer, None

    except Exception as error:
        return None, str(error)


# ---------------------- DISPLAY ----------------------------

def show_passage(passage, number=None):
    title = passage.get("grantha", "Unknown Grantha")

    if number:
        title = f"{number}. {title}"

    with st.container(border=True):
        st.markdown(f"#### {title}")

        location = []

        if passage.get("sthana"):
            location.append(passage["sthana"])

        if passage.get("adhyaya"):
            location.append(passage["adhyaya"])

        if passage.get("shloka"):
            location.append("Shloka " + passage["shloka"])

        if location:
            st.caption(" | ".join(location))

        st.markdown("**Original Text**")
        st.write(passage.get("text") or "Not available")

        if passage.get("hindi"):
            st.markdown("**Hindi Meaning**")
            st.write(passage["hindi"])

        if passage.get("english"):
            st.markdown("**English Meaning**")
            st.write(passage["english"])

        if passage.get("status"):
            st.caption("Verification: " + passage["status"])

        if passage.get("record_id"):
            st.caption("Record ID: " + passage["record_id"])


# ==========================================================
# MAIN INTERFACE
# ==========================================================

tab_search, tab_ai, tab_about = st.tabs([
    "🔎 Knowledge Search",
    "🤖 AYURSUTRA AI Assistant",
    "📚 About Project"
])


# ---------------------- TAB 1 ------------------------------

with tab_search:
    st.subheader("Classical Ayurveda Knowledge Search")

    query = st.text_input(
        "Search Sanskrit term, disease or keyword",
        placeholder="Example: jwara, agni, dosha"
    )

    if st.button("Search Knowledge", type="primary"):
        if not query.strip():
            st.warning("Search keyword enter karein.")

        else:
            results = search_corpus(query, working_df)

            st.write(f"### Results: {len(results)}")

            if results.empty:
                st.warning("No matching records found.")

            else:
                passages = dataframe_to_passages(results)

                for number, passage in enumerate(passages, 1):
                    show_passage(passage, number)

                st.download_button(
                    "Download Search Results CSV",
                    data=results.drop(
                        columns=["_score"],
                        errors="ignore"
                    ).to_csv(
                        index=False
                    ).encode("utf-8-sig"),
                    file_name="ayursutra_search_results.csv",
                    mime="text/csv"
                )


# ---------------------- TAB 2 ------------------------------

with tab_ai:
    st.subheader("🤖 Evidence-Based Research Assistant")

    st.write(
        "Hindi ya English mein Ayurveda ka question poochhein. "
        "System available classical passages retrieve karke "
        "AyurParam se explanation generate karega."
    )

    question = st.text_area(
        "Your question",
        placeholder="Manda agni kya hoti hai?",
        height=110
    )

    if st.button(
        "Find Evidence & Generate Answer",
        type="primary"
    ):

        if not question.strip():
            st.warning("Pehle question enter karein.")

        else:
            with st.spinner("Classical evidence retrieve ho raha hai..."):

                passages = retrieve_curated(question)

                if not passages:
                    results = retrieve_context(
                        question,
                        working_df,
                        limit=6
                    )

                    passages = dataframe_to_passages(results)

            if not passages:
                st.warning(
                    "Is question ke liye relevant evidence nahi mila. "
                    "Question ko kisi Sanskrit term ya Grantha keyword "
                    "ke saath dobara try karein."
                )

            else:
                st.success(
                    f"{len(passages)} classical evidence passages retrieved."
                )

                with st.spinner("AyurParam answer generate kar raha hai..."):
                    answer, error = ayurparam_generate(
                        question,
                        passages
                    )

                st.markdown("### AyurParam Explanation")

                if answer:
                    st.write(answer)

                else:
                    st.warning(
                        "AyurParam response unavailable. "
                        "Retrieved original evidence neeche diya gaya hai."
                    )

                    if error:
                        st.caption(error)

                st.markdown("### Source References")

                for passage in passages:
                    reference = (
                        f"**{passage.get('grantha', '')}** — "
                        f"{passage.get('adhyaya', '')} — "
                        f"Shloka {passage.get('shloka', '')}"
                    )
                    st.markdown("- " + reference)

                with st.expander("View Original Classical Evidence"):
                    for number, passage in enumerate(passages, 1):
                        show_passage(passage, number)


# ---------------------- TAB 3 ------------------------------

with tab_about:
    st.subheader("About AYURSUTRA AI")

    st.write("""
    AYURSUTRA AI is an educational research prototype
    for exploring digitized classical Ayurveda literature.

    **Core features:**
    - Multi-grantha knowledge corpus
    - Sanskrit keyword-based search
    - Grantha-wise filtering
    - Original text and available translations
    - Evidence retrieval
    - AyurParam AI-assisted explanation
    - Source references
    - CSV export

    **Research limitations:**
    - General retrieval uses keyword overlap, not
      semantic embedding-based retrieval.
    - AI output requires verification against original texts.
    - Source translations and mappings may be incomplete.
    - It is not a diagnostic or treatment system.

    **Version:** V10
    """)

    st.caption(
        "AYURSUTRA AI — Classical Ayurveda Knowledge Search & Research Assistant"
    )


# ---------------------- FOOTER -----------------------------

st.divider()

st.caption(
    "Educational and research use only. "
    "Verify classical references before academic or clinical use."
)
