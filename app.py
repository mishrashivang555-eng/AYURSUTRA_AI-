import os
import re
from pathlib import Path

import pandas as pd
import requests
import streamlit as st


# =========================================================
# AYURSUTRA AI - COMPLETE APP
# =========================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------- DESIGN -----------------------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #eaf5e9, #f5f8ef);
    color: #183b2b;
}
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1200px;
}
.main-title {
    background: linear-gradient(90deg, #174d35, #397b50);
    color: white;
    padding: 22px;
    border-radius: 14px;
    text-align: center;
    margin-bottom: 15px;
}
.main-title h1 {
    color: white;
    margin: 0;
    font-size: 34px;
}
.main-title p {
    color: #e5f5e9;
    margin: 8px 0 0 0;
}
.result-card {
    background: white;
    border: 1px solid #d7e6d8;
    border-left: 5px solid #348052;
    padding: 18px;
    border-radius: 10px;
    margin: 12px 0;
    color: #203c2d;
}
.result-card h4 {
    color: #17623a;
    margin-top: 0;
}
.small-note {
    color: #54715d;
    font-size: 13px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #d7e6d8;
    padding: 12px;
    border-radius: 10px;
}
.stButton button {
    background-color: #216b43;
    color: white;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)


# -------------------- HEADER -----------------------------

st.markdown("""
<div class="main-title">
    <h1>🌿 AYURSUTRA AI</h1>
    <p>Classical Ayurveda Knowledge Search & Research Assistant</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    "A digital knowledge-search prototype for classical Ayurveda texts. "
    "Use original passages and their available translations for reference."
)


# -------------------- DATA SOURCE -------------------------

V8_FILE = "ayusutra_search_corpus_v8_8_granthas.csv"

V8_URL = (
    "https://raw.githubusercontent.com/"
    "mishrashivang555-eng/AYURSUTRA_AI-/"
    "main/ayusutra_search_corpus_v8_8_granthas.csv"
)

V7_FILE = "ayusutra_search_corpus_v7_hindi_meaning.csv"


@st.cache_data(show_spinner="Loading Ayurveda knowledge corpus...")
def load_data():

    possible_files = [
        V8_FILE,
        V7_FILE,
        "ayusutra_search_corpus_v7.csv"
    ]

    for filename in possible_files:
        path = Path(filename)
        if path.exists():
            try:
                return pd.read_csv(path, low_memory=False), filename
            except Exception:
                pass

    try:
        response = requests.get(V8_URL, timeout=45)
        response.raise_for_status()

        from io import BytesIO
        data = pd.read_csv(BytesIO(response.content), low_memory=False)

        return data, "GitHub V8 Corpus"

    except Exception as error:
        st.error("Corpus load nahi ho paya.")
        st.code(str(error))
        return pd.DataFrame(), None


df, data_source = load_data()


# -------------------- HELPERS ----------------------------

def find_column(data, candidates):
    lookup = {str(col).strip().lower(): col for col in data.columns}

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    for col in data.columns:
        name = str(col).lower()
        for candidate in candidates:
            if candidate.lower() in name:
                return col

    return None


def safe_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def get_setting(name, default=""):
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(name, default)


def clean_text(value):
    value = safe_text(value)
    return re.sub(r"\s+", " ", value).strip()


# -------------------- CHECK DATA -------------------------

if df.empty:
    st.error(
        "AYURSUTRA corpus load nahi hua. "
        "GitHub par V8 CSV file aur repository access check karein."
    )
    st.stop()

grantha_col = find_column(df, ["grantha", "granth", "text_name"])
sthana_col = find_column(df, ["sthana", "khanda", "khand"])
adhyaya_col = find_column(
    df, ["adhyaya_number", "adhyaya", "chapter", "chapter_number"]
)
original_col = find_column(
    df, ["original_text", "mula_text", "text", "shloka"]
)
hindi_col = find_column(
    df, ["hindi_meaning", "hindi_translation", "meaning_hindi"]
)
english_col = find_column(
    df, ["english_meaning", "english_translation", "meaning_english"]
)
status_col = find_column(
    df, ["verification_status", "status", "review_status"]
)
record_type_col = find_column(df, ["record_type"])
translation_type_col = find_column(df, ["translation_type"])
source_col = find_column(
    df, ["source_xml_id", "source_id", "source_reference"]
)
notes_col = find_column(
    df, ["editorial_notes", "notes", "remarks"]
)

if not grantha_col or not original_col:
    st.error("Corpus mein grantha ya original_text column nahi mila.")
    st.write("Available columns:", list(df.columns))
    st.stop()


# -------------------- DASHBOARD --------------------------

total_records = len(df)
total_granthas = df[grantha_col].nunique()

metric1, metric2, metric3 = st.columns(3)

metric1.metric("Total Records", f"{total_records:,}")
metric2.metric("Available Granthas", total_granthas)
metric3.metric("Corpus Version", "V8")

st.caption(f"Data source: {data_source}")


# -------------------- SIDEBAR FILTERS --------------------

st.sidebar.title("🌿 AYURSUTRA MENU")
st.sidebar.caption("Classical Ayurveda Knowledge Database")

grantha_options = ["All Granthas"] + sorted(
    df[grantha_col].dropna().astype(str).unique().tolist()
)

selected_grantha = st.sidebar.selectbox(
    "Select Grantha",
    grantha_options
)

filtered_df = df.copy()

if selected_grantha != "All Granthas":
    filtered_df = filtered_df[
        filtered_df[grantha_col].astype(str) == selected_grantha
    ]

if status_col:
    status_options = ["All Statuses"] + sorted(
        filtered_df[status_col].dropna().astype(str).unique().tolist()
    )

    selected_status = st.sidebar.selectbox(
        "Verification Status",
        status_options
    )

    if selected_status != "All Statuses":
        filtered_df = filtered_df[
            filtered_df[status_col].astype(str) == selected_status
        ]

st.sidebar.metric("Filtered Records", f"{len(filtered_df):,}")

if st.sidebar.button("Refresh Corpus"):
    st.cache_data.clear()
    st.rerun()


# -------------------- TABS -------------------------------

tab1, tab2, tab3 = st.tabs([
    "🔎 Knowledge Search",
    "🤖 AyurParam AI Assistant",
    "📚 About Project"
])


# =========================================================
# TAB 1 - KNOWLEDGE SEARCH
# =========================================================

with tab1:

    st.subheader("Search Classical Ayurveda Texts")

    search_query = st.text_input(
        "Enter keyword / Sanskrit term / disease / concept",
        placeholder="Example: jwara, agni, dosha, śriyaṃ"
    )

    search_button = st.button(
        "Search Knowledge",
        type="primary",
        key="search_knowledge"
    )

    if search_button:

        if not search_query.strip():
            st.warning("Please enter a search keyword.")

        else:
            query = search_query.strip().lower()

            searchable_columns = [
                col for col in [
                    original_col,
                    hindi_col,
                    english_col,
                    sthana_col,
                    adhyaya_col
                ] if col is not None
            ]

            mask = pd.Series(False, index=filtered_df.index)

            for col in searchable_columns:
                mask = mask | filtered_df[col].fillna("").astype(
                    str
                ).str.lower().str.contains(
                    re.escape(query),
                    regex=True
                )

            results = filtered_df[mask].copy()

            st.write(f"### Search Results: {len(results):,}")

            if results.empty:
                st.warning(
                    "No matching records found. "
                    "Try another keyword or select All Granthas."
                )

            else:
                display_limit = 100

                for index, (_, row) in enumerate(
                    results.head(display_limit).iterrows(), start=1
                ):

                    grantha = safe_text(row.get(grantha_col, ""))
                    original = safe_text(row.get(original_col, ""))

                    hindi = (
                        safe_text(row.get(hindi_col, ""))
                        if hindi_col else ""
                    )

                    english = (
                        safe_text(row.get(english_col, ""))
                        if english_col else ""
                    )

                    sthana = (
                        safe_text(row.get(sthana_col, ""))
                        if sthana_col else ""
                    )

                    adhyaya = (
                        safe_text(row.get(adhyaya_col, ""))
                        if adhyaya_col else ""
                    )

                    status = (
                        safe_text(row.get(status_col, ""))
                        if status_col else ""
                    )

                    with st.container():
                        st.markdown('<div class="result-card">', unsafe_allow_html=True)

                        st.markdown(f"#### {index}. {grantha}")

                        if sthana or adhyaya:
                            st.caption(
                                f"Sthana/Khanda: {sthana or 'Not available'}"
                                f" | Adhyaya: {adhyaya or 'Not available'}"
                            )

                        st.markdown("**Original Text**")
                        st.write(original or "Original text unavailable.")

                        if hindi:
                            st.markdown("**Hindi Meaning**")
                            st.write(hindi)
                        else:
                            st.info("Hindi meaning not available in this record.")

                        if english:
                            st.markdown("**English Meaning**")
                            st.write(english)

                        if status:
                            st.caption(f"Verification status: {status}")

                        if source_col:
                            source_value = safe_text(row.get(source_col, ""))
                            if source_value:
                                st.caption(f"Source reference: {source_value}")

                        if notes_col:
                            note = safe_text(row.get(notes_col, ""))
                            if note:
                                st.caption(f"Editorial notes: {note}")

                        st.markdown('</div>', unsafe_allow_html=True)

                if len(results) > display_limit:
                    st.info(
                        f"Showing first {display_limit} results. "
                        "Refine your search to narrow the results."
                    )

                csv_data = results.to_csv(index=False).encode("utf-8-sig")

                st.download_button(
                    "⬇️ Download Search Results CSV",
                    data=csv_data,
                    file_name="ayursutra_search_results.csv",
                    mime="text/csv"
                )

    else:
        st.info(
            "Search a Sanskrit term, disease, concept or keyword "
            "to explore the available classical text records."
        )


# =========================================================
# TAB 2 - AYURPARAM AI ASSISTANT
# =========================================================

with tab2:

    st.subheader("🤖 AyurParam Research Assistant")

    st.write(
        "Ask a question in Hindi or English. "
        "The assistant can use matching corpus passages as reference context."
    )

    api_url = get_setting("AYURPARAM_API_URL")
    api_key = get_setting("AYURPARAM_API_KEY")

    if not api_url:
        st.warning(
            "AyurParam API URL configured nahi hai. "
            "Streamlit Secrets mein AYURPARAM_API_URL add karein."
        )

    question = st.text_area(
        "Ask your Ayurveda question",
        placeholder="Ayurveda mein Tridosha ke naam aur unka basic role batao.",
        height=110
    )

    def get_reference_context(user_question, data, limit=6):

        query = user_question.lower()

        search_cols = [
            col for col in [
                original_col,
                hindi_col,
                english_col
            ] if col is not None
        ]

        mask = pd.Series(False, index=data.index)

        for col in search_cols:
            mask = mask | data[col].fillna("").astype(
                str
            ).str.lower().str.contains(
                re.escape(query),
                regex=True
            )

        matches = data[mask].head(limit)

        if matches.empty:
            words = [
                word for word in re.findall(r"\w+", query)
                if len(word) >= 3
            ]

            for word in words[:5]:
                for col in search_cols:
                    mask = mask | data[col].fillna("").astype(
                        str
                    ).str.lower().str.contains(
                        re.escape(word),
                        regex=True
                    )

            matches = data[mask].head(limit)

        context_parts = []

        for _, row in matches.iterrows():

            item = []

            item.append(
                "Grantha: " + safe_text(row.get(grantha_col, ""))
            )

            if sthana_col:
                item.append(
                    "Sthana/Khanda: " +
                    safe_text(row.get(sthana_col, ""))
                )

            item.append(
                "Original text: " +
                safe_text(row.get(original_col, ""))
            )

            if hindi_col:
                item.append(
                    "Hindi meaning: " +
                    safe_text(row.get(hindi_col, ""))
                )

            if english_col:
                item.append(
                    "English meaning: " +
                    safe_text(row.get(english_col, ""))
                )

            if status_col:
                item.append(
                    "Verification status: " +
                    safe_text(row.get(status_col, ""))
                )

            context_parts.append("\n".join(item))

        return "\n\n".join(context_parts), len(matches)


    def call_ayurparam(user_question, context):

        if not api_url:
            return None, "API URL missing."

        prompt = f"""
You are AyurParam, an Ayurveda classical knowledge research assistant.

Answer the user's question in clear Hindi unless the user asks otherwise.

Use the supplied classical text context carefully.
Do not invent Sanskrit quotations, shloka numbers, references,
or translations.

Clearly distinguish:
1. Information directly present in the supplied corpus.
2. General explanatory information.
3. Information that is not available or needs verification.

Do not present your answer as a medical diagnosis or prescription.
Do not claim that an unverified passage is independently verified.

CLASSICAL TEXT CONTEXT:
{context if context else "No matching corpus passages were retrieved."}

USER QUESTION:
{user_question}

ANSWER:
"""

        headers = {
            "Content-Type": "application/json"
        }

        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": "ayurparam",
            "prompt": prompt,
            "max_tokens": 700,
            "temperature": 0.3
        }

        try:
            response = requests.post(
                api_url,
                headers=headers,
                json=payload,
                timeout=180
            )

            response.raise_for_status()
            result = response.json()

            choices = result.get("choices", [])

            if not choices:
                return None, "API response mein choices nahi mile."

            answer = choices[0].get("text", "")

            if not answer:
                message = choices[0].get("message", {})
                answer = message.get("content", "")

            if not answer:
                return None, "AI response empty hai."

            return answer.strip(), None

        except requests.exceptions.Timeout:
            return None, "AyurParam CPU server ne response dene mein zyada samay liya."

        except requests.exceptions.RequestException as error:
            return None, f"API connection error: {error}"

        except Exception as error:
            return None, f"Unexpected error: {error}"


    if st.button(
        "Generate AI Answer",
        type="primary",
        key="generate_ai"
    ):

        if not question.strip():
            st.warning("Pehle apna question likhein.")

        elif not api_url:
            st.error(
                "API URL missing hai. Streamlit Secrets configure karein."
            )

        else:
            with st.spinner(
                "AyurParam CPU model response generate kar raha hai..."
            ):

                context, reference_count = get_reference_context(
                    question,
                    filtered_df
                )

                answer, error = call_ayurparam(
                    question,
                    context
                )

            if error:
                st.error(error)

            else:
                st.markdown("### AyurParam Answer")
                st.markdown(answer)

                st.caption(
                    f"Corpus reference passages retrieved: {reference_count}"
                )

                if reference_count:
                    with st.expander("View retrieved corpus context"):
                        st.text(context)

                st.info(
                    "Research disclaimer: AI-generated content requires "
                    "verification against authoritative classical editions "
                    "and qualified expert review. It is not a substitute "
                    "for professional medical advice."
                )


# =========================================================
# TAB 3 - ABOUT PROJECT
# =========================================================

with tab3:

    st.subheader("📚 About AYURSUTRA AI")

    st.markdown("""
    **AYURSUTRA AI** is a classical Ayurveda knowledge-search
    and research-assistance prototype.

    ### Project objectives

    - Search digitized classical Ayurveda passages.
    - Organize text records by Grantha.
    - Display available Hindi and English meanings.
    - Show source and verification information.
    - Provide an experimental AI-assisted research interface.

    ### Current corpus

    """)

    if grantha_col:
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
    ### Important limitations

    - Corpus coverage varies between texts.
    - Some records do not have Hindi or English translations.
    - Digitized passages may require editorial and textual verification.
    - Bhavaprakasha coverage is partial.
    - AI-generated explanations are experimen
