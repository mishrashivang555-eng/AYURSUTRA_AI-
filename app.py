import os
import re
import unicodedata
from io import BytesIO

import pandas as pd
import requests
import streamlit as st


# ==========================================================
# AYURSUTRA AI V10 - V9 CORPUS + AYURPARAM
# ==========================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide"
)

REPO = "https://raw.githubusercontent.com/mishrashivang555-eng/AYURSUTRA_AI-/main/"

V9_FILE = "ayusutra_search_corpus_v9_8_granthas.csv"
V8_FILE = "ayusutra_search_corpus_v8_8_granthas.csv"
MAP_FILE = "agni_grahani_query_mapping_v1.csv"

V9_URL = REPO + V9_FILE
V8_URL = REPO + V8_FILE
MAP_URL = REPO + MAP_FILE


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
    "An educational research prototype for exploring digitized "
    "classical Ayurveda texts using evidence-based retrieval "
    "and AI-assisted explanations."
)


# ---------------------- HELPERS ---------------------------

def normalize(text):
    text = unicodedata.normalize("NFC", str(text))
    return re.sub(r"\s+", " ", text).strip().lower()


def setting(key, default=""):
    try:
        value = st.secrets.get(key, default)
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(key, default)


def read_csv_source(filename, url):
    if os.path.exists(filename):
        try:
            return pd.read_csv(
                filename,
                dtype=str
            ).fillna(""), filename
        except Exception:
            pass

    response = requests.get(url, timeout=90)
    response.raise_for_status()

    data = pd.read_csv(
        BytesIO(response.content),
        dtype=str
    ).fillna("")

    return data, "GitHub: " + filename


# ---------------------- AYURPARAM -------------------------

def ayurparam_generate(question, passages):
    api_url = setting("AYURPARAM_API_URL", "").strip()
    model = setting("AYURPARAM_MODEL", "ayurparam").strip()
    api_key = setting("AYURPARAM_API_KEY", "").strip()

    if not api_url:
        return None, "AYURPARAM_API_URL missing in Streamlit Secrets."

    evidence = []

    for i, p in enumerate(passages[:6], 1):
        evidence.append(
            f"[{i}] Grantha: {p.get('grantha', '')}\n"
            f"Adhyaya: {p.get('adhyaya', '')}\n"
            f"Shloka: {p.get('shloka', '')}\n"
            f"Original text: {p.get('text', '')}\n"
            f"Hindi meaning: {p.get('hindi', '')}\n"
            f"English meaning: {p.get('english', '')}"
        )

    prompt = f"""
You are an Ayurveda classical-text research assistant.

Answer in clear Hindi using ONLY the supplied evidence.
Do not invent Sanskrit verses, references, translations,
dosages, diagnoses or treatment recommendations.

If the evidence is insufficient, clearly say so.
Distinguish the source text from your explanation.
Mention the supplied Grantha, Adhyaya and Shloka references.
This is educational research, not personal medical advice.

QUESTION:
{question}

RETRIEVED CLASSICAL EVIDENCE:
{chr(10).join(evidence)}

Write a concise Hindi explanation.
If the source text is unclear or incomplete, state that limitation.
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


# ---------------------- LOAD DATA -------------------------

@st.cache_data(show_spinner="Loading AYURSUTRA knowledge corpus...")
def load_corpus():
    errors = []

    for filename, url in [
        (V9_FILE, V9_URL),
        (V8_FILE, V8_URL)
    ]:
        try:
            return read_csv_source(filename, url)
        except Exception as error:
            errors.append(f"{filename}: {error}")

    return pd.DataFrame(), " | ".join(errors)


@st.cache_data(show_spinner="Loading curated knowledge mapping...")
def load_mapping():
    try:
        return read_csv_source(MAP_FILE, MAP_URL)[0], None
    except Exception as error:
        return pd.DataFrame(), str(error)


df, source_name = load_corpus()
mapping_df, mapping_error = load_mapping()

if df.empty:
    st.error("Knowledge corpus load nahi hua.")
    st.code(str(source_name))
    st.stop()


# ---------------------- COLUMN DETECTION ------------------

def find_column(candidates):
    columns = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    for name in candidates:
        if name.lower() in columns:
            return columns[name.lower()]

    return None


def val(row, column):
    if column is None:
        return ""

    value = row.get(column, "")

    if pd.isna(value):
        return ""

    return str(value).strip()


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
    "sthana", "khanda"
])

adhyaya_col = find_column([
    "adhyaya_name", "adhyaya", "chapter"
])

adhyaya_number_col = find_column([
    "adhyaya_number"
])

shloka_col = find_column([
    "shloka_number"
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
    st.error("Required columns grantha/original_text nahi mile.")
    st.write(list(df.columns))
    st.stop()


# ---------------------- DASHBOARD -------------------------

corpus_version = (
    "V9" if V9_FILE in str(source_name) else "V8"
)

st.success(f"Corpus loaded successfully: {source_name}")

c1, c2, c3 = st.columns(3)

c1.metric("Total Records", f"{len(df):,}")
c2.metric("Total Granthas", df[grantha_col].nunique())
c3.metric("Corpus Version", corpus_version)


# ---------------------- SIDEBAR ---------------------------

st.sidebar.title("🌿 AYURSUTRA AI")
st.sidebar.caption("Knowledge Database")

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


# ---------------------- SEARCH FUNCTION -------------------

def search_corpus(query, data, limit=100):
    query = normalize(query)

    if not query:
        return data.iloc[0:0]

    searchable = [
        col for col in [
            grantha_col,
            original_col,
            hindi_col,
            english_col,
            sthana_col,
            adhyaya_col
        ]
        if col is not None
    ]

    mask = pd.Series(False, index=data.index)

    for column in searchable:
        mask |= data[column].astype(str).map(
            normalize
        ).str.contains(
            re.escape(query),
            regex=True,
            na=False
        )

    return data[mask].head(limit)


# ---------------------- GENERAL RETRIEVAL -----------------

def retrieve_context(question, data, limit=6):
    words = [
        word for word in re.findall(
            r"\w+", normalize(question)
        )
        if len(word) >= 3
    ]

    if not words:
        return data.iloc[0:0]

    searchable = [
        col for col in [
            original_col,
            hindi_col,
            english_col
        ]
        if col is not None
    ]

    scores = pd.Series(
        0,
        index=data.index,
        dtype="int64"
    )

    for word in words[:12]:
        for column in searchable:
            matches = data[column].astype(str).map(
                normalize
            ).str.contains(
                re.escape(word),
                regex=True,
                na=False
            )

            scores += matches.astype(int)

    selected = data.loc[scores > 0].copy()
    selected["_score"] = scores[scores > 0]

    return selected.sort_values(
        "_score",
        ascending=False
    ).head(limit)


# ---------------------- CURATED RAG -----------------------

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
        "dhatu pachan", "dhatu paka", "धातुपाक", "धातु पाक"
    ],
    "agni ka pachan": [
        "agni ka pachan", "digestion by agni", "पाचन क्रिया"
    ],
    "agni ke liye sneh": [
        "agni ke liye sneh", "sneha and agni"
    ],
    "agni ke prakar": [
        "agni ke prakar", "types of agni",
        "13 agni", "अग्नि के प्रकार"
    ]
}

TOPIC_EXPLANATIONS = {
    "manda agni": (
        "स्रोत में मन्दाग्नि के कारण भोजन के अपक्व रहने "
        "तथा उससे संबंधित अवस्थाओं का वर्णन मिलता है।"
    ),
    "vishamagni": (
        "स्रोत में विषम अग्नि द्वारा धातुओं के असमान "
        "पाचन का वर्णन मिलता है।"
    ),
    "tikshnagni": (
        "स्रोत में तीक्ष्ण अग्नि द्वारा धातुओं को "
        "विशोषित करने का वर्णन मिलता है।"
    ),
    "grahani aur agni": (
        "स्रोत में ग्रहणी को अग्नि का अधिष्ठान बताया गया है "
        "और भोजन के पाचन से उसका संबंध समझाया गया है।"
    ),
    "agni deepana": (
        "स्रोत में अग्नि दीपने से संबंधित आहार और औषधीय "
        "विषयों का उल्लेख है।"
    ),
    "dhatu pachan": (
        "स्रोत में धातुओं के क्रमिक परिवर्तन तथा उनके "
        "प्रसाद और किट्ट भागों के निर्माण का वर्णन है।"
    ),
    "agni ka pachan": (
        "स्रोत में अग्नि, भोजन के पाचन और धातुओं के "
        "पोषण से संबंधित विवरण मिलता है।"
    ),
    "agni ke liye sneh": (
        "स्रोत में स्नेह और अग्नि के संबंध में कुछ विशेष "
        "स्थितियों का वर्णन मिलता है।"
    ),
    "agni ke prakar": (
        "उपलब्ध चयनित श्लोक अग्नि की कुछ कार्यात्मक "
        "अवस्थाओं का वर्णन करते हैं।"
    )
}


def identify_topic(question):
    q = normalize(question)

    for topic, aliases in QUERY_ALIASES.items():
        if any(normalize(alias) in q for alias in aliases):
            return topic

    return None


def retrieve_curated(question):
    topic = identify_topic(question)

    if topic is None:
        return None

    if mapping_df.empty:
        return {
            "status": "MAPPING_UNAVAILABLE",
            "topic": topic,
            "passages": []
        }

    required = [
        "query_topic",
        "record_id",
        "grantha",
        "adhyaya_name",
        "shloka_number",
        "original_text",
        "mapping_status"
    ]

    missing = [
        col for col in required
        if col not in mapping_df.columns
    ]

    if missing:
        return {
            "status": "MAPPING_UNAVAILABLE",
            "topic": topic,
            "passages": [],
            "error": "Missing mapping columns: " + ", ".join(missing)
        }

    selected = mapping_df[
        mapping_df["query_topic"].astype(str) == topic
    ].drop_duplicates(subset=["record_id"])

    passages = []

    for _, row in selected.iterrows():
        passages.append({
            "grantha": val(row, "grantha"),
            "adhyaya": val(row, "adhyaya_name"),
            "shloka": val(row, "shloka_number"),
            "record_id": val(row, "record_id"),
            "text": val(row, "original_text"),
            "hindi": "",
            "english": "",
            "status": val(row, "mapping_status")
        })

    return {
        "status": "SUCCESS" if passages else "NO_EVIDENCE",
        "topic": topic,
        "answer": TOPIC_EXPLANATIONS.get(topic, ""),
        "passages": passages
    }


# ---------------------- DISPLAY PASSAGES ------------------

def show_passage(row, number=None):
    title = val(row, grantha_col)

    if number:
        title = f"{number}. {title}"

    with st.container(border=True):
        st.markdown(f"#### {title}")

        location = []

        if sthana_col:
            location.append(val(row, sthana_col))

        if adhyaya_col:
            location.append(val(row, adhyaya_col))

        if shloka_col:
            location.append(
                "Shloka " + val(row, shloka_col)
            )

        if location:
            st.caption(
                " | ".join(x for x in location if x)
            )

        st.markdown("**Original Text**")
        st.write(val(row, original_col) or "Not available")

        if hindi_col:
            st.markdown("**Hindi Meaning**")
            st.write(val(row, hindi_col) or "Not available")

        if english_col:
            st.markdown("**English Meaning**")
            st.write(val(row, english_col) or "Not available")

        if status_col:
            st.caption(
                "Verification: " + val(row, status_col)
            )

        if source_col and val(row, source_col):
            st.caption(
                "Source: " + val(row, source_col)
            )


def show_curated_evidence(result):
    for p in result["passages"]:
        with st.container(border=True):
            st.markdown(
                f"**{p['grantha']} — {p['adhyaya']} — "
                f"श्लोक {p['shloka']}**"
            )
            st.write(p["text"])


# ==========================================================
# MAIN TABS
# ==========================================================

tab_search, tab_ai, tab_about = st.tabs([
    "🔎 Knowledge Search",
    "🤖 AYURSUTRA AI Assistant",
    "📚 About Project"
])


# ---------------------- TAB 1: SEARCH ---------------------

with tab_search:
    st.subheader("Classical Ayurveda Knowledge Search")

    query = st.text_input(
        "Search Sanskrit term, disease or keyword",
        placeholder="Example: jwara, agni, dosha",
        key="search_query"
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
                for number, (_, row) in enumerate(
                    results.iterrows(), 1
                ):
                    show_passage(row, number)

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


# ---------------------- TAB 2: AYURPARAM ------------------

with tab_ai:
    st.subheader(
        "🤖 AYURSUTRA Evidence-Based Research Assistant"
    )

    st.write(
        "Hindi ya English mein Ayurveda ka question poochhein. "
        "System classical passages retrieve karke AyurParam se "
        "evidence-based explanation generate karega."
    )

    question = st.text_area(
        "Your question",
        placeholder="Manda agni kya hoti hai?",
        height=110,
        key="rag_question"
    )

    if st.button(
        "Find Evidence & Generate Answer",
        type="primary"
    ):

        if not question.strip():
            st.warning("Pehle question enter karein.")

        else:
            with st.spinner(
                "Classical evidence retrieve ho raha hai..."
            ):
                result = retrieve_curated(question)

            if result is not None:

                if result["status"] == "MAPPING_UNAVAILABLE":
                    st.error(
                        "Curated mapping load nahi hui. "
                        "Mapping CSV aur uske columns check karein."
                    )

                    if result.get("error"):
                        st.caption(result["error"])

                elif result["status"] == "NO_EVIDENCE":
                    st.warning(
                        "Is topic ke liye mapped evidence nahi mila."
                    )

                else:
                    st.success(
                        "Curated source evidence retrieved."
                    )

                    with st.spinner(
                        "AyurParam explanation generate kar raha hai..."
                    ):
                        ai_answer, ai_error = ayurparam_generate(
                            question,
                            result["passages"]
                        )

                    st.markdown("### AyurParam Explanation")

                    if ai_answer:
                        st.write(ai_answer)
                    else:
                        st.warning(
                            "AyurParam response unavailable. "
                            "Curated source summary dikhayi ja rahi hai."
                        )
                        st.write(result["answer"])

                        if ai_error:
                            st.caption(ai_error)

                    st.markdown("### Source References")

                    for p in result["passages"]:
                        st.markdown(
                            f"- **{p['grantha']}** — "
                            f"{p['adhyaya']}, "
                            f"श्लोक {p['shloka']}"
                        )

                    with st.expander(
                        "View original Sanskrit evidence"
                    ):
                        show_curated_evidence(result)

            else:
                results =
