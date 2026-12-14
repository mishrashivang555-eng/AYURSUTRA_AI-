import os
import re
from io import BytesIO

import pandas as pd
import requests
import streamlit as st


# ==========================================================
# AYURSUTRA AI - FINAL CPU VERSION
# ==========================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide"
)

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
.result {
    background: white;
    border: 1px solid #d4e5d6;
    border-left: 5px solid #348052;
    padding: 16px;
    border-radius: 10px;
    margin-bottom: 14px;
}
.result h4 {
    color: #17623a;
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
    "classical Ayurveda texts."
)


# ---------------------- CONFIGURATION ---------------------

V8_FILENAME = "ayusutra_search_corpus_v8_8_granthas.csv"

V8_URL = (
    "https://raw.githubusercontent.com/"
    "mishrashivang555-eng/AYURSUTRA_AI-/"
    "main/ayusutra_search_corpus_v8_8_granthas.csv"
)


def setting(key, default=""):
    try:
        value = st.secrets.get(key, default)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(key, default)


# ---------------------- LOAD CORPUS -----------------------

@st.cache_data(show_spinner="Loading AYURSUTRA knowledge corpus...")
def load_corpus():
    if os.path.exists(V8_FILENAME):
        try:
            return pd.read_csv(V8_FILENAME, low_memory=False), V8_FILENAME
        except Exception:
            pass

    try:
        response = requests.get(V8_URL, timeout=60)
        response.raise_for_status()
        data = pd.read_csv(
            BytesIO(response.content),
            low_memory=False
        )
        return data, "GitHub V8"
    except Exception as error:
        return pd.DataFrame(), str(error)


df, source_name = load_corpus()

if df.empty:
    st.error("Corpus load nahi hua. V8 CSV file aur GitHub URL check karein.")
    st.code(str(source_name))
    st.stop()


# ---------------------- COLUMN DETECTION ------------------

def find_column(candidates):
    columns = {str(c).strip().lower(): c for c in df.columns}

    for name in candidates:
        if name.lower() in columns:
            return columns[name.lower()]

    for column in df.columns:
        normalized = str(column).strip().lower()
        if any(name.lower() in normalized for name in candidates):
            return column

    return None


def val(row, column):
    if column is None:
        return ""
    value = row.get(column, "")
    if pd.isna(value):
        return ""
    return str(value).strip()


grantha_col = find_column(["grantha", "granth", "text_name"])
original_col = find_column(["original_text", "mula_text", "shloka", "text"])
hindi_col = find_column(["hindi_meaning", "hindi_translation"])
english_col = find_column(["english_meaning", "english_translation"])
sthana_col = find_column(["sthana", "khanda", "khand"])
adhyaya_col = find_column(["adhyaya_number", "adhyaya", "chapter"])
status_col = find_column(["verification_status", "review_status"])
source_col = find_column(["source_xml_id", "source_reference", "source_id"])
record_type_col = find_column(["record_type"])
translation_type_col = find_column(["translation_type"])
notes_col = find_column(["editorial_notes", "notes"])

if grantha_col is None or original_col is None:
    st.error("Required columns grantha/original_text nahi mile.")
    st.write("Available columns:", list(df.columns))
    st.stop()


# ---------------------- DASHBOARD -------------------------

st.success(f"Corpus loaded successfully: {source_name}")

c1, c2, c3 = st.columns(3)
c1.metric("Total Records", f"{len(df):,}")
c2.metric("Total Granthas", df[grantha_col].nunique())
c3.metric("Corpus Version", "V8")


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
    query = query.strip().lower()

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
        mask |= data[column].fillna("").astype(str).str.lower().str.contains(
            re.escape(query),
            regex=True,
            na=False
        )

    return data[mask].head(limit)


# ---------------------- AI CONTEXT ------------------------

def retrieve_context(question, data, limit=6):
    words = [
        word for word in re.findall(r"\w+", question.lower())
        if len(word) >= 3
    ]

    if not words:
        return "", 0

    searchable = [
        col for col in [
            original_col,
            hindi_col,
            english_col
        ]
        if col is not None
    ]

    scores = pd.Series(0, index=data.index, dtype="int64")

    for word in words[:12]:
        for column in searchable:
            matches = data[column].fillna("").astype(str).str.lower().str.contains(
                re.escape(word),
                regex=True,
                na=False
            )
            scores += matches.astype(int)

    selected = data.loc[scores > 0].copy()
    selected["_score"] = scores[scores > 0]
    selected = selected.sort_values("_score", ascending=False).head(limit)

    passages = []

    for _, row in selected.iterrows():
        parts = [
            "Grantha: " + val(row, grantha_col),
            "Original text: " + val(row, original_col)
        ]

        if sthana_col:
            parts.append("Sthana/Khanda: " + val(row, sthana_col))
        if adhyaya_col:
            parts.append("Adhyaya: " + val(row, adhyaya_col))
        if hindi_col:
            parts.append("Hindi meaning: " + val(row, hindi_col))
        if english_col:
            parts.append("English meaning: " + val(row, english_col))
        if status_col:
            parts.append("Verification status: " + val(row, status_col))
        if source_col:
            parts.append("Source: " + val(row, source_col))

        passages.append("\n".join(parts))

    return "\n\n".join(passages), len(selected)


# ---------------------- AYURPARAM API ---------------------

def call_ayurparam(question, context):
    api_url = setting("AYURPARAM_API_URL").strip()
    api_key = setting("AYURPARAM_API_KEY").strip()
    model_name = setting("AYURPARAM_MODEL", "ayurparam")

    if not api_url:
        return None, "AYURPARAM_API_URL Streamlit Secrets mein missing hai."

    prompt = f"""
You are AyurParam, an Ayurveda classical knowledge research assistant.

Answer in clear Hindi unless another language is requested.
Use the supplied passages as references.
Do not invent quotations, shloka numbers, or source references.
Clearly identify information that is unavailable or uncertain.
Do not provide a medical diagnosis or claim clinical validation.

CLASSICAL CORPUS CONTEXT:
{context if context else "No matching passages found in the corpus."}

QUESTION:
{question}

ANSWER:
"""

    headers = {"Content-Type": "application/json"}

    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model_name,
        "prompt": prompt,
        "max_tokens": 700,
        "temperature": 0.2
    }

    try:
        response = requests.post(
            api_url,
            headers=headers,
            json=payload,
            timeout=240
        )
        response.raise_for_status()

        result = response.json()
        choices = result.get("choices", [])

        if not choices:
            return None, "API response mein choices nahi mile."

        answer = choices[0].get("text", "")

        if not answer:
            answer = choices[0].get("message", {}).get("content", "")

        if not answer:
            return None, "AyurParam ne empty response diya."

        return answer.strip(), None

    except requests.exceptions.Timeout:
        return None, "CPU model timeout. Server ko running rakhein aur dobara try karein."
    except requests.exceptions.RequestException as error:
        return None, f"API connection error: {error}"
    except Exception as error:
        return None, f"Response error: {error}"


# ==========================================================
# MAIN TABS
# ==========================================================

tab_search, tab_ai, tab_about = st.tabs([
    "🔎 Knowledge Search",
    "🤖 AyurParam AI",
    "📚 About Project"
])


# ---------------------- TAB 1: SEARCH ---------------------

with tab_search:
    st.subheader("Classical Ayurveda Knowledge Search")

    query = st.text_input(
        "Search Sanskrit term, disease or keyword",
        placeholder="Example: jwara, agni, dosha, śriyaṃ"
    )

    if st.button("Search Knowledge", type="primary"):
        if not query.strip():
            st.warning("Search keyword enter karein.")
        else:
            results = search_corpus(query, working_df)

            st.write(f"### Results: {len(results)}")

            if results.empty:
                st.warning("No matching records found. Another keyword try karein.")
            else:
                for number, (_, row) in enumerate(results.iterrows(), 1):
                    with st.container(border=True):
                        st.markdown(
                            f"#### {number}. {val(row, grantha_col)}"
                        )

                        if sthana_col or adhyaya_col:
                            st.caption(
                                f"Sthana/Khanda: {val(row, sthana_col) or 'N/A'}"
                                f" | Adhyaya: {val(row, adhyaya_col) or 'N/A'}"
                            )

                        st.markdown("**Original Text**")
                        st.write(val(row, original_col) or "Not available")

                        if hindi_col:
                            hindi = val(row, hindi_col)
                            st.markdown("**Hindi Meaning**")
                            st.write(hindi if hindi else "Not available")

                        if english_col:
                            english = val(row, english_col)
                            st.markdown("**English Meaning**")
                            st.write(english if english else "Not available")

                        if status_col:
                            st.caption(
                                "Verification: " + val(row, status_col)
                            )

                        if source_col:
                            reference = val(row, source_col)
                            if reference:
                                st.caption("Source: " + reference)

                        if translation_type_col:
                            translation_type = val(row, translation_type_col)
                            if translation_type:
                                st.caption(
                                    "Translation type: " + translation_type
                                )

                        if record_type_col:
                            record_type = val(row, record_type_col)
                            if record_type:
                                st.caption("Record type: " + record_type)

                        if notes_col:
                            notes = val(row, notes_col)
                            if notes:
                                st.caption("Editorial notes: " + notes)

                st.download_button(
                    "Download Search Results CSV",
                    data=results.to_csv(index=False).encode("utf-8-sig"),
                    file_name="ayursutra_search_results.csv",
                    mime="text/csv"
                )
    else:
        st.info("Keyword enter karke Search Knowledge dabayein.")


# ---------------------- TAB 2: AYURPARAM ------------------

with tab_ai:
    st.subheader("🤖 AyurParam AI Research Assistant")

    st.write(
        "AyurParam CPU model se Ayurveda-related questions poochhein. "
        "Relevant corpus passages context ke roop mein diye jayenge."
    )

    question = st.text_area(
        "Your question",
        placeholder="Ayurveda mein Tridosha ke naam aur unka basic role batao.",
        height=120
    )

    if st.button("Generate AI Answer", type="primary"):
        if not question.strip():
            st.warning("Pehle question enter karein.")
        else:
            with st.spinner("AyurParam CPU model answer generate kar raha hai..."):
                context, reference_count = retrieve_context(
                    question,
                    working_df
                )

                answer, error = call_ayurparam(question, context)

            if error:
                st.error(error)
            else:
                st.markdown("### AyurParam Answer")
                st.markdown(answer)

                st.caption(
                    f"Corpus passages retrieved: {reference_count}"
                )

                if reference_count:
                    with st.expander("View retrieved classical passages"):
                        st.text(context)

                st.info(
                    "Research disclaimer: AI-generated content is experimental. "
                    "Verify quotations and interpretations against authoritative "
                    "classical editions and expert review. Not medical advice."
                )


# ---------------------- TAB 3: ABOUT ----------------------

with tab_about:
    st.subheader("About AYURSUTRA AI")

    st.markdown("""
    **AYURSUTRA AI** is a Classical Ayurveda Knowledge Search
    and Research Assistant prototype.

    ### Main features

    - Search across digitized classical Ayurveda texts.
    - Filter records by Grantha.
    - Display original Sanskrit passages.
    - Display available Hindi and English meanings.
    - Show source and verification information.
    - Experimental AyurParam AI research assistant.
    - Export search results as CSV.

    ### Corpus coverage
    """)

    counts = (
        df.groupby(grantha_col)
        .size()
        .reset_index(name="Records")
        .sort_values("Records", ascending=False)
    )

    st.dataframe(
        counts,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("""
    ### Current limitations

    - Coverage and translation availability differ between Granthas.
    - Some passages require editorial verification.
    - Bhavaprakasha coverage is partial.
    - AI-generated explanations require human review.
    - The prototype is intended for education and research, not diagnosis.
    """)


# ---------------------- FOOTER ----------------------------

st.divider()

st.markdown(
    "<center>🌿 AYURSUTRA AI | Classical Ayurveda Knowledge "
    "Search & Research Assistant</center>",
    unsafe_allow_html=True
)
