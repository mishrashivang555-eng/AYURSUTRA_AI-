import os
import re
import html
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

try:
    from streamlit_mic_recorder import speech_to_text
    VOICE_AVAILABLE = True
except Exception:
    VOICE_AVAILABLE = False


# =========================================================
# AYURSUTRA AI | CLASSICAL AYURVEDA KNOWLEDGE PLATFORM
# =========================================================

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
[data-testid="stHeader"],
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
    padding: 30px;
    border-radius: 18px;
    margin-bottom: 20px;
}
.hero h1 {
    color: white !important;
    font-size: 36px;
    font-weight: 800;
}
.hero p {
    color: #E8F5E9 !important;
}
h1, h2, h3, h4 {
    color: #174D35 !important;
}
p, label, li, .stMarkdown {
    color: #17291E;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: white;
    border: 1px solid #B9D4B7;
    border-radius: 14px;
}
.stTextInput input, .stTextArea textarea {
    background: white !important;
    color: #17291E !important;
    border: 1px solid #7CA486 !important;
}
.stSelectbox div[data-baseweb="select"] {
    background: white;
    color: #17291E;
}
.stButton button {
    background: #1E6844;
    color: white !important;
    border-radius: 10px;
    border: none;
    font-weight: 600;
}
.stButton button:hover {
    background: #12472E;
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
    font-size: 17px;
    line-height: 1.9;
    white-space: pre-wrap;
}
.meaning-text {
    background: #F8FAF6;
    color: #26382B;
    border-left: 4px solid #91A978;
    border-radius: 8px;
    padding: 14px;
    font-size: 15px;
    line-height: 1.8;
    white-space: pre-wrap;
}
.footer {
    color: #47634E;
    text-align: center;
    font-size: 13px;
    padding: 15px;
}
</style>
""", unsafe_allow_html=True)


# -------------------- CONFIGURATION --------------------

def get_setting(name, default=""):
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, default).strip()


API_URL = get_setting("AYURPARAM_API_URL")
API_KEY = get_setting("AYURPARAM_API_KEY")


# -------------------- DATA LOADING --------------------

@st.cache_data
def load_data():
    possible_files = [
        "ayusutra_search_corpus_v8_8_granthas.csv",
        "ayusutra_search_corpus_v8.csv",
        "ayusutra_search_corpus_v7_hindi_meaning.csv",
        "ayusutra_search_corpus_v7.csv"
    ]

    for filename in possible_files:
        path = BASE_DIR / filename
        if path.exists():
            data = pd.read_csv(
                path,
                encoding="utf-8",
                low_memory=False
            )
            return data, filename

    raise FileNotFoundError(
        "V8/V7 corpus CSV nahi mili. "
        "V8 CSV ko app.py ke saath GitHub root mein upload karein."
    )


try:
    df, CORPUS_FILE = load_data()
except Exception as error:
    st.error(f"Corpus loading error: {error}")
    st.stop()


# -------------------- HELPERS --------------------

def clean(value, default="Not available"):
    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    value = str(value).strip()

    if not value or value.lower() in ("nan", "none"):
        return default

    return value


def find_column(names):
    for name in names:
        if name in df.columns:
            return name
    return None


GRANTHA_COL = find_column(["grantha"])
ORIGINAL_COL = find_column(["original_text"])
HINDI_COL = find_column(["hindi_meaning"])
ENGLISH_COL = find_column(["english_meaning"])
STHANA_COL = find_column(["sthana", "khanda_name"])
ADHYAYA_COL = find_column(["adhyaya_name", "adhyaya"])
ADHYAYA_NO_COL = find_column(["adhyaya_number"])
SHLOKA_COL = find_column(["shloka_number", "unit_number"])
STATUS_COL = find_column(["verification_status"])
RECORD_ID_COL = find_column(["record_id"])
SOURCE_COL = find_column(["source_url"])


def get_value(row, column, default="Not available"):
    if not column:
        return default
    return clean(row.get(column), default)


def row_search_text(row):
    columns = [
        "original_text",
        "hindi_meaning",
        "english_meaning",
        "grantha",
        "sthana",
        "khanda_name",
        "adhyaya_name",
        "adhyaya_number",
        "shloka_number",
        "record_id"
    ]

    parts = []
    for col in columns:
        if col in row.index:
            parts.append(clean(row[col], ""))

    return " ".join(parts).casefold()


def search_records(data, question, selected_grantha="All Granthas"):
    terms = [
        term.casefold()
        for term in re.findall(r"\w+", question, flags=re.UNICODE)
        if len(term) > 1
    ]

    if not terms:
        return data.iloc[0:0].copy()

    search_data = data.copy()

    if selected_grantha != "All Granthas":
        search_data = search_data[
            search_data[GRANTHA_COL].astype(str) == selected_grantha
        ]

    searchable = search_data.apply(row_search_text, axis=1)

    scores = searchable.apply(
        lambda text: sum(1 for term in terms if term in text)
    )

    results = search_data.loc[scores > 0].copy()
    results["_search_score"] = scores[scores > 0]

    results = results.sort_values(
        "_search_score",
        ascending=False
    )

    return results


# -------------------- RESULT DISPLAY --------------------

def show_result(row, number):
    grantha = get_value(row, GRANTHA_COL)
    sthana = get_value(row, STHANA_COL)
    adhyaya = get_value(row, ADHYAYA_COL)
    adhyaya_no = get_value(row, ADHYAYA_NO_COL)
    shloka = get_value(row, SHLOKA_COL)

    original = get_value(row, ORIGINAL_COL)
    hindi = get_value(
        row,
        HINDI_COL,
        "Hindi meaning is not available in this record."
    )
    english = get_value(
        row,
        ENGLISH_COL,
        "English meaning is not available in this record."
    )

    with st.container(border=True):
        st.markdown(
            f'<div class="result-heading">🌿 {number}. '
            f'{html.escape(grantha)}</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"**Sthana/Khanda:** {sthana}  |  "
            f"**Adhyaya:** {adhyaya}  |  "
            f"**Adhyaya No.:** {adhyaya_no}"
        )

        st.markdown(f"**Shloka / Reference:** {shloka}")

        st.divider()
        st.markdown("#### 📜 Original Classical Text")

        st.markdown(
            '<div class="sanskrit-text">' +
            html.escape(original) +
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown("#### 🇮🇳 Hindi Meaning")

        st.markdown(
            '<div class="meaning-text">' +
            html.escape(hindi) +
            '</div>',
            unsafe_allow_html=True
        )

        if english != "English meaning is not available in this record.":
            with st.expander("English meaning"):
                st.write(english)

        with st.expander("🔎 Source and verification details"):
            st.write(
# AyurParam API configuration: Streamlit Secrets + env fallback
            try:
                api_url = st.secrets.get("AYURPARAM_API_URL", "")
                api_key = st.secrets.get("AYURPARAM_API_KEY", "")
            except Exception:
                api_url = ""
                api_key = ""

            api_url = api_url or os.getenv("AYURPARAM_API_URL", "")
            api_key = api_key or os.getenv("AYURPARAM_API_KEY", "")

            if api_url and api_key and not matches.empty:

                context = "\n\n".join(
                    f"""Reference {i}
Grantha: {safe_text(row, grantha_col)}
Sthana: {safe_text(row, sthana_col)}
Adhyaya: {safe_text(row, adhyaya_col)}
Original text: {safe_text(row, original_col)}
Hindi meaning: {safe_text(row, hindi_col)}
English meaning: {safe_text(row, english_col)}
Verification: {safe_text(row, status_col)}
"""
                    for i, (_, row) in enumerate(matches.iterrows(), 1)
                )

                prompt = f"""### Instruction:
You are AYURSUTRA AI, a classical Ayurveda research assistant.

Answer in clear Hindi.
Use the supplied classical references as evidence.
Mention the grantha and available reference details.
Never invent shlokas, translations or citations.
If evidence is insufficient, clearly state that.
Do not provide diagnosis, treatment or prescriptions.

Question:
{research_question}

Retrieved references:
{context}

Give a concise, structured Hindi research answer.

### Response:
"""

                payload = {
                    "model": "ayurparam",
                    "prompt": prompt,
                    "temperature": 0.2,
                    "max_tokens": 450,
                    "echo": False
                }

                try:
                    response = requests.post(
                        api_url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json"
                        },
                        json=payload,
                        timeout=240
                    )

                    response.raise_for_status()
                    result = response.json()
                    answer = result["choices"][0]["text"].strip()

                    st.markdown("### 🧠 AyurParam AI Research Response")

                    if answer:
                        st.write(answer)
                    else:
                        st.warning("Model returned an empty answer.")

                except Exception as e:
                    st.error(f"AyurParam API error: {e}")

            else:
                st.info(
                    "Classical references retrieved. "
                    "AyurParam API URL or API key is not configured."
                )
If the references do not answer the question, clearly say so.
Distinguish source text from interpretation.
This is educational research, not diagnosis or prescription.

User question:
{question}

Retrieved classical references:
{context}

Write a concise, structured answer in Hindi.
Mention limitations if the available references are insufficient.

### Response:
"""

    payload = {
        "model": "ayurparam",
        "prompt": prompt,
        "max_tokens": 450,
        "temperature": 0.2,
        "echo": False
    }

    try:
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=240
        )

        response.raise_for_status()
        result = response.json()

        answer = result["choices"][0]["text"].strip()

        if not answer:
            return None, "Model ne empty response diya."

        return answer, None

    except requests.exceptions.Timeout:
        return None, "Model response timeout ho gaya. Dobara try karein."

    except requests.exceptions.RequestException as error:
        return None, f"API connection error: {error}"

    except Exception as error:
        return None, f"Response processing error: {error}"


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

    if GRANTHA_COL:
        st.metric(
            "Represented Granthas",
            int(df[GRANTHA_COL].nunique())
        )

    st.caption(f"Loaded corpus: {CORPUS_FILE}")

    if API_URL and API_KEY:
        st.success("AI API settings detected")
    else:
        st.warning("AI API settings not configured")

    st.divider()
    st.caption(
        "Research prototype. Textual verification and "
        "scholarly review are ongoing."
    )


# -------------------- GRANTHA FILTER --------------------

if not GRANTHA_COL:
    st.error("Corpus mein grantha column nahi mila.")
    st.stop()

grantha_list = sorted(
    df[GRANTHA_COL].dropna().astype(str).unique().tolist()
)

selected_grantha = st.selectbox(
    "📖 Filter by Grantha",
    ["All Granthas"] + grantha_list
)


# -------------------- TABS --------------------

search_tab, research_tab, about_tab = st.tabs([
    "🔎 Classical Text Search",
    "🧠 AI Research Assistant",
    "ℹ️ About AYURSUTRA"
])


# =========================================================
# TAB 1: CLASSICAL TEXT SEARCH
# =========================================================

with search_tab:
    st.markdown("### 🔎 Search Classical Ayurveda")

    voice_text = ""

    if VOICE_AVAILABLE:
        try:
            voice_text = speech_to_text(
                language="hi-IN",
                start_prompt="🎙️ Start Voice Search",
                stop_prompt="⏹️ Stop Recording",
                just_once=True,
                use_container_width=True,
                key="voice_search"
            ) or ""
        except Exception:
            voice_text = ""

    query = st.text_input(
        "Enter Sanskrit, Hindi or English keyword",
        value=voice_text,
        placeholder="ज्वर, वात, पित्त, jvara, fever, vamana..."
    )

    if query.strip():
        results = search_records(
            df,
            query,
            selected_grantha
        )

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
            st.caption("Showing up to 100 matching records.")

            for number, (_, row) in enumerate(
                results.head(100).iterrows(),
                start=1
            ):
                show_result(row, number)

            csv_data = results.drop(
                columns=["_search_score"],
                errors="ignore"
            ).to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "⬇️ Download Search Results CSV",
                data=csv_data,
                file_name="ayusutra_search_results.csv",
                mime="text/csv"
            )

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

        st.markdown("### Available Granthas")

        for grantha in grantha_list:
            st.write(f"📖 {grantha}")


# =========================================================
# TAB 2: AI RESEARCH ASSISTANT
# =========================================================

with research_tab:
    st.markdown("### 🧠 AYURSUTRA AI Research Assistant")

    st.write(
        "Ask a question. The system first retrieves matching "
        "classical text records, then sends those references "
        "to AyurParam for a research-oriented response."
    )

    research_question = st.text_area(
        "Ask your Ayurveda research question",
        placeholder=(
            "उदाहरण: चरक संहिता में ज्वर के प्रमुख लक्षण "
            "और संबंधित संदर्भ बताइए।"
        ),
        height=110,
        key="research_question"
    )

    if st.button(
        "Generate AI Research Response",
        type="primary",
        use_container_width=True
    ):
        if not research_question.strip():
            st.warning("Please enter a research question.")

        else:
            with st.spinner(
                "Searching classical references..."
            ):
                references = search_records(
                    df,
                    research_question,
                    selected_grantha
                )

            if references.empty:
                st.warning(
                    "Is question ke liye corpus mein matching "
                    "references nahi mile. Search terms badlein."
                )

            else:
                st.success(
                    f"{len(references)} matching references retrieved."
                )

                st.markdown("#### 📚 Retrieved Classical References")

                for i, (_, row) in enumerate(
                    references.head(6).iterrows(),
                    start=1
                ):
                    with st.expander(
                        f"Reference {i}: "
                        f"{get_value(row, GRANTHA_COL)}"
                    ):
                        st.write(
                            "**Original text:**",
                            get_value(row, ORIGINAL_COL)
                        )
                        st.write(
                            "**Hindi meaning:**",
                            get_value(row, HINDI_COL)
                        )
                        st.write(
                            "**Verification:**",
                            get_value(row, STATUS_COL)
                        )

                if not API_URL or not API_KEY:
                    st.warning(
                        "References mil gaye, lekin AyurParam API "
                        "settings configured nahi hain."
                    )

                else:
                    with st.spinner(
                        "AyurParam CPU model is generating response..."
                    ):
                        answer, error = call_ayurparam(
                            research_question,
                            references
                        )

                    if error:
                        st.error(error)

                    else:
                        st.markdown("### 🌿 AyurParam AI Response")
                        st.markdown(answer)

                        st.caption(
                            "AI-generated research explanation. "
                            "Verify interpretations against the "
                            "original classical source."
                        )


# =========================================================
# TAB 3: ABOUT
# =========================================================

with about_tab:
    st.markdown("### About AYURSUTRA AI")

    st.write(
        "AYURSUTRA AI is a classical Ayurveda knowledge "
        "search and research prototype."
    )

    st.markdown("#### Current corpus")

    st.write(f"Total records: {len(df):,}")
    st.write(f"Total granthas: {df[GRANTHA_COL].nunique()}")

    st.markdown("#### Current capabilities")

    st.write("- Classical text keyword search")
    st.write("- Grantha-wise filtering")
    st.write("- Hindi and English meanings where available")
    st.write("- Source and verification metadata")
    st.write("- AI-assisted reference-based research response")

    st.markdown("#### Important limitations")

    st.write(
        "Some records may not have Hindi or English meanings. "
        "Some digitized passages are pending scholarly verification. "
        "AI-generated explanations may contain errors."
    )

    st.write(
        "The system is intended for educational and research use. "
        "It is not a diagnostic or prescription tool."
    )


# -------------------- DISCLAIMER --------------------

st.divider()

st.warning(
    "Educational and research use only. Search results and AI "
    "responses are not a diagnosis or prescription. "
    "Consult a qualified Ayurveda physician for medical advice."
)

st.divider()

st.warning(
    "Educational and research use only. Search results and AI "
    "responses are not a diagnosis or prescription. "
    "Consult a qualified Ayurveda physician for medical advice."
)

st.markdown(
    """
    <div class="footer">
        AYURSUTRA AI • Classical Ayurveda Knowledge Search • Research Prototype
    </div>
    """,
    unsafe_allow_html=True
)
