import streamlit as st
import pandas as pd
import json
import os
import requests
from pathlib import Path

try:
    from streamlit_mic_recorder import speech_to_text
    MIC_AVAILABLE = True
except Exception:
    MIC_AVAILABLE = False

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide"
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: #edf5ed;
    color: #183326;
}
section[data-testid="stSidebar"] {
    background: #dcebdd;
}
.hero {
    background: linear-gradient(120deg,#123d2c,#26734b);
    padding: 26px;
    border-radius: 16px;
    color: white;
    margin-bottom: 20px;
}
.hero h1 {color:white;}
.hero p {color:#e4f3e5;}
.result-card {
    background: white;
    border: 1px solid #cbdcca;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}
.small-note {
    color: #52665a;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

ROOT = Path(__file__).parent
CSV_PATH = ROOT / "ayusutra_search_corpus_v7_hindi_meaning.csv"
DICT_PATH = ROOT / "data" / "processed" / "ayusutra_multilingual_dictionary_v1.json"

# ---------------- LOAD DATA ----------------

@st.cache_data
def load_data():
    if not CSV_PATH.exists():
        raise FileNotFoundError("Corpus CSV file is missing.")

    data = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    data.columns = data.columns.str.strip()
    return data

@st.cache_data
def load_dictionary():
    if DICT_PATH.exists():
        try:
            return json.loads(DICT_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

try:
    df = load_data()
    dictionary = load_dictionary()
except Exception as e:
    st.error(f"Data loading error: {e}")
    st.stop()

if "grantha" not in df.columns or "original_text" not in df.columns:
    st.error("Required corpus columns are missing.")
    st.stop()

# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
<h1>🌿 AYURSUTRA AI</h1>
<p>Classical Ayurveda Knowledge Search and Research Assistant</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    f"Corpus records: {len(df):,} | "
    f"Grantha collections: {df['grantha'].nunique()}"
)

# ---------------- SIDEBAR ----------------

st.sidebar.title("📚 Grantha Library")

grantha_options = ["All Granthas"] + sorted(
    df["grantha"].dropna().astype(str).unique().tolist()
)

selected_grantha = st.sidebar.selectbox(
    "Select Grantha",
    grantha_options
)

if "verification_status" in df.columns:
    statuses = sorted(
        df["verification_status"].dropna().astype(str).unique().tolist()
    )
    selected_status = st.sidebar.selectbox(
        "Verification Status",
        ["All Statuses"] + statuses
    )
else:
    selected_status = "All Statuses"

show_limit = st.sidebar.selectbox(
    "Results per page",
    [10, 20, 50, 100],
    index=1
)

st.sidebar.markdown("---")
st.sidebar.caption("Research prototype • Educational use only")

# ---------------- SEARCH HELPERS ----------------

def expand_query(query):
    terms = [query.strip().lower()]

    for concept, synonyms in dictionary.items():
        values = [str(concept)] + [
            str(x) for x in synonyms
        ]

        if any(
            value.lower() == query.strip().lower()
            or (
                len(value) > 2
                and value.lower() in query.lower()
            )
            for value in values
        ):
            terms.extend(values)

    return list(dict.fromkeys(
        term.lower() for term in terms if term.strip()
    ))

def search_corpus(query):
    terms = expand_query(query)

    searchable_columns = [
        "original_text",
        "hindi_meaning",
        "grantha",
        "sthana",
        "adhyaya_name",
        "adhyaya_number",
        "shloka_number",
        "record_id"
    ]

    available = [
        c for c in searchable_columns if c in df.columns
    ]

    combined = pd.Series("", index=df.index)

    for col in available:
        combined = combined + " " + df[col].fillna("").astype(str)

    mask = combined.str.lower().apply(
        lambda value: any(term in value for term in terms)
    )

    results = df.loc[mask].copy()

    if selected_grantha != "All Granthas":
        results = results[
            results["grantha"].astype(str) == selected_grantha
        ]

    if (
        selected_status != "All Statuses"
        and "verification_status" in results.columns
    ):
        results = results[
            results["verification_status"].astype(str)
            == selected_status
        ]

    return results

# ---------------- SEARCH INTERFACE ----------------

tab_search, tab_ai, tab_about = st.tabs([
    "🔎 Grantha Search",
    "🤖 AI Research Assistant",
    "ℹ️ About"
])

with tab_search:
    st.subheader("Search Classical Ayurveda")

    voice_query = ""

    if MIC_AVAILABLE:
        try:
            voice_query = speech_to_text(
                language="hi-IN",
                start_prompt="🎙️ Speak",
                stop_prompt="⏹️ Stop",
                just_once=True,
                use_container_width=True,
                key="ayursutra_voice"
            ) or ""
        except Exception:
            voice_query = ""

    query = st.text_input(
        "Search Sanskrit, Hindi or English",
        value=voice_query,
        placeholder="उदाहरण: ज्वर, वात, अग्नि, fever..."
    )

    if query.strip():
        results = search_corpus(query)

        st.success(
            f"{len(results):,} matching passages found"
        )

        if results.empty:
            st.info("No matching passage found. Try another keyword.")
        else:
            st.caption(
                "Results are retrieved from the available corpus. "
                "A search match does not itself establish textual verification."
            )

            st.download_button(
                "⬇️ Download search results CSV",
                data=results.to_csv(index=False).encode("utf-8-sig"),
                file_name="ayusutra_search_results.csv",
                mime="text/csv"
            )

            for _, row in results.head(show_limit).iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"### 🌿 {row.get('grantha', 'Unknown Grantha')}"
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write(
                            "**Sthana:**",
                            row.get("sthana", "Not available")
                        )

                    with col2:
                        st.write(
                            "**Adhyaya:**",
                            row.get("adhyaya_name", "Not available")
                        )

                    st.write(
                        "**Shloka number:**",
                        row.get("shloka_number", "Not available")
                    )

                    st.markdown("**Original Sanskrit Text**")
                    st.write(row.get("original_text", ""))

                    meaning = row.get("hindi_meaning", "")

                    if pd.notna(meaning) and str(meaning).strip():
                        st.markdown("**हिंदी अर्थ**")
                        st.write(str(meaning))
                    else:
                        st.info("इस रिकॉर्ड का हिंदी अर्थ उपलब्ध नहीं है।")

                    if "verification_status" in row.index:
                        st.caption(
                            "Verification: "
                            + str(row.get("verification_status", "Not available"))
                        )

                    if "source_url" in row.index:
                        url = row.get("source_url")
                        if pd.notna(url) and str(url).startswith("http"):
                            st.markdown(f"[Open source]({url})")

                    with st.expander("Record details"):
                        for field in [
                            "record_id",
                            "source_xml_id",
                            "internal_record_id",
                            "record_type",
                            "hindi_meaning_source",
                            "hindi_meaning_review_status"
                        ]:
                            if field in row.index:
                                st.write(f"**{field}:** {row[field]}")

    else:
        st.info(
            "Enter a keyword or use the microphone to search the Grantha Library."
        )

# ---------------- AI RESEARCH ASSISTANT ----------------

with tab_ai:
    st.subheader("🤖 AYURSUTRA AI Research Assistant")

    st.write(
        "Ask a question about classical Ayurveda. "
        "The system first retrieves relevant passages from the corpus."
    )

    question = st.text_area(
        "Your research question",
        placeholder="चरक संहिता में ज्वर का वर्णन कहाँ मिलता है?"
    )

    ask = st.button(
        "Generate Research Response",
        type="primary"
    )

    if ask:
        if not question.strip():
            st.warning("Please enter a question.")
        else:
            retrieved = search_corpus(question)

            if retrieved.empty:
                st.warning(
                    "No matching corpus passages found. "
                    "Try a Sanskrit, Hindi or English keyword."
                )
            else:
                context_parts = []

                for _, row in retrieved.head(5).iterrows():
                    context_parts.append(
                        "Grantha: " + str(row.get("grantha", "")) +
                        "\nSthana: " + str(row.get("sthana", "")) +
                        "\nAdhyaya: " + str(row.get("adhyaya_name", "")) +
                        "\nOriginal text: " + str(row.get("original_text", "")) +
                        "\nHindi meaning: " + str(row.get("hindi_meaning", ""))
                    )

                context = "\n\n".join(context_parts)

                st.markdown("### Retrieved classical references")

                for i, passage in enumerate(context_parts, 1):
                    with st.expander(f"Reference {i}", expanded=(i == 1)):
                        st.write(passage)

                # Optional OpenAI-compatible AyurParam inference endpoint
                api_url = st.secrets.get(
                    "AYURPARAM_API_URL",
                    os.getenv("AYURPARAM_API_URL", "")
                )

                api_key = st.secrets.get(
                    "AYURPARAM_API_KEY",
                    os.getenv("AYURPARAM_API_KEY", "")
                )

                if api_url:
                    prompt = f"""
You are AYURSUTRA AI, a classical Ayurveda research assistant.

Answer the user's question using only the supplied retrieved passages.
Do not invent shlokas, references, or translations.
Clearly state when the evidence is insufficient.
Do not diagnose or prescribe treatment.

User question:
{question}

Retrieved passages:
{context}
"""

                    try:
                        headers = {
                            "Content-Type": "application/json"
                        }

                        if api_key:
                            headers["Authorization"] = f"Bearer {api_key}"

                        response = requests.post(
                            api_url,
                            headers=headers,
                            json={
                                "model": "ayurparam",
                                "messages": [
                                    {
                                        "role": "system",
                                        "content": "You are a careful Ayurveda research assistant."
                                    },
                                    {
                                        "role": "user",
                                        "content": prompt
                                    }
                                ],
                                "temperature": 0.2,
                                "max_tokens": 700
                            },
                            timeout=120
                        )

                        response.raise_for_status()
                        answer = response.json()["choices"][0]["message"]["content"]

                        st.markdown("### AyurParam AI Response")
                        st.write(answer)
                        st.success("Response received from configured AI endpoint.")

                    except Exception as e:
                        st.error(
                            "AI endpoint could not generate a response. "
                            "Retrieved references are still available."
                        )
                        st.caption(str(e))

                else:
                    st.warning(
                        "AyurParam inference endpoint is not configured yet. "
                        "The passages above are retrieved references, not an AI-generated answer."
                    )

# ---------------- ABOUT ----------------

with tab_about:
    st.subheader("About AYURSUTRA AI")

    st.write("""
    AYURSUTRA AI is a research prototype for searching classical
    Ayurveda literature.

    Current capabilities:
    - Multi-grantha corpus search
    - Sanskrit text retrieval
    - Available Hindi meaning display
    - Verification and source metadata
    - CSV export
    - Retrieval-based research interface

    Important limitations:
    - Some grantha collections may be partial.
    - Some Hindi meanings are unavailable.
    - Textual verification is still pending for some records.
    - AI-generated responses require a separately configured
      AyurParam inference endpoint.
    """)

    st.info(
        "For educational and research use only. "
        "Not a diagnostic or treatment recommendation system."
    )

st.divider()
st.caption(
    "AYURSUTRA AI | Classical Ayurveda Knowledge Search | Research Prototype"
)
