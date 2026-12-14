import os
import json
import requests
import pandas as pd
import streamlit as st

# --------------------------------------------------
# AYURSUTRA AI
# Classical Ayurveda Knowledge Search
# --------------------------------------------------

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# DESIGN / CSS
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #9fc9a8 0%, #76aa83 100%);
    color: #173b25;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: #d7eadb;
}

[data-testid="stSidebar"] * {
    color: #173b25 !important;
}

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}

h1, h2, h3, h4 {
    color: #123d24 !important;
    font-weight: 800 !important;
}

p, label, span {
    color: #183b27;
}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] {
    background: #ffffff !important;
    color: #173b25 !important;
    border-radius: 9px;
}

.stButton button {
    background: #176b3a;
    color: white !important;
    border: none;
    border-radius: 9px;
    font-weight: 700;
    padding: 0.55rem 1rem;
}

.stButton button:hover {
    background: #0e512b;
    color: white !important;
}

.result-card {
    background: #ffffff;
    border: 2px solid #d1e5d5;
    border-radius: 15px;
    padding: 20px;
    margin: 14px 0;
    box-shadow: 0 4px 12px rgba(20, 60, 30, 0.12);
}

.result-card h4 {
    color: #14532d !important;
    margin-top: 0;
}

.sanskrit-text {
    color: #172f20;
    font-size: 19px;
    line-height: 1.9;
    font-weight: 600;
    white-space: pre-wrap;
}

.hindi-text {
    color: #245c37;
    font-size: 16px;
    line-height: 1.8;
    white-space: pre-wrap;
}

.meta-text {
    color: #52665a;
    font-size: 13px;
}

.hero {
    background: #ffffff;
    border-radius: 18px;
    padding: 24px;
    margin-bottom: 22px;
    border-left: 7px solid #176b3a;
    box-shadow: 0 5px 16px rgba(20, 60, 30, 0.12);
}

.hero-title {
    color: #14532d;
    font-size: 34px;
    font-weight: 900;
}

.hero-subtitle {
    color: #476453;
    font-size: 16px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 14px;
    border-radius: 12px;
    border: 1px solid #d1e5d5;
}

hr {
    border-color: #c5ddca;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

CORPUS_PATHS = [
    "ayusutra_search_corpus_v7_hindi_meaning.csv",
    "data/processed/ayusutra_search_corpus_v7_hindi_meaning.csv",
    "ayusutra_search_corpus_v7.csv",
]

DICTIONARY_PATHS = [
    "data/processed/ayusutra_multilingual_dictionary_v1.json",
    "ayusutra_multilingual_dictionary_v1.json",
]


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_corpus():
    for path in CORPUS_PATHS:
        if os.path.exists(path):
            try:
                data = pd.read_csv(path).fillna("")
                return data, path
            except Exception as error:
                st.error(f"CSV loading error: {error}")

    return pd.DataFrame(), None


@st.cache_data
def load_dictionary():
    for path in DICTIONARY_PATHS:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as file:
                    return json.load(file)
            except Exception:
                pass
    return {}


df, corpus_file = load_corpus()
dictionary = load_dictionary()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_value(row, column):
    if column in row.index:
        value = row[column]
        if pd.notna(value):
            return str(value).strip()
    return ""


def expand_query(query):
    words = [query.strip()]

    if not dictionary:
        return words

    query_lower = query.lower()

    for key, value in dictionary.items():
        key_text = str(key).lower()

        if key_text in query_lower:
            if isinstance(value, list):
                words.extend([str(item) for item in value])
            elif isinstance(value, str):
                words.append(value)
            elif isinstance(value, dict):
                words.extend(str(item) for item in value.values())

    return list(dict.fromkeys(words))


def search_corpus(data, query):
    if data.empty or not query.strip():
        return pd.DataFrame()

    searchable_columns = [
        "original_text",
        "hindi_meaning",
        "grantha",
        "sthana",
        "adhyaya_name",
        "adhyaya_number",
        "shloka_number",
        "record_id",
    ]

    available = [
        col for col in searchable_columns
        if col in data.columns
    ]

    if not available:
        return pd.DataFrame()

    terms = expand_query(query)
    mask = pd.Series(False, index=data.index)

    for term in terms:
        term = str(term).strip()
        if not term:
            continue

        for col in available:
            mask = mask | data[col].astype(str).str.contains(
                term,
                case=False,
                regex=False,
                na=False
            )

    return data[mask].copy()


def show_result(row, number):
    grantha = get_value(row, "grantha")
    sthana = get_value(row, "sthana")
    adhyaya = get_value(row, "adhyaya_name")
    adhyaya_no = get_value(row, "adhyaya_number")
    shloka_no = get_value(row, "shloka_number")
    original = get_value(row, "original_text")
    hindi = get_value(row, "hindi_meaning")
    source = get_value(row, "source_url")
    verification = get_value(row, "verification_status")
    record_id = get_value(row, "record_id")

    st.markdown('<div class="result-card">', unsafe_allow_html=True)

    st.markdown(
        f"<h4>Result {number}: {grantha or 'Classical Grantha'}</h4>",
        unsafe_allow_html=True
    )

    details = []
    if sthana:
        details.append(f"Sthana: {sthana}")
    if adhyaya:
        details.append(f"Adhyaya: {adhyaya}")
    elif adhyaya_no:
        details.append(f"Adhyaya No.: {adhyaya_no}")
    if shloka_no:
        details.append(f"Shloka: {shloka_no}")
    if record_id:
        details.append(f"Record ID: {record_id}")

    if details:
        st.markdown(
            f'<div class="meta-text">{" | ".join(details)}</div>',
            unsafe_allow_html=True
        )

    st.markdown("**मूल संस्कृत पाठ**")
    st.markdown(
        f'<div class="sanskrit-text">{original or "मूल पाठ उपलब्ध नहीं है।"}</div>',
        unsafe_allow_html=True
    )

    st.markdown("**हिंदी अर्थ**")
    if hindi:
        st.markdown(
            f'<div class="hindi-text">{hindi}</div>',
            unsafe_allow_html=True
        )
    else:
        st.info("इस रिकॉर्ड का हिंदी अर्थ अभी उपलब्ध नहीं है।")

    if verification:
        st.caption(f"Verification status: {verification}")

    if source:
        st.markdown(f"[Source / मूल स्रोत]({source})")

    st.markdown("</div>", unsafe_allow_html=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="hero-title">🌿 AYURSUTRA AI</div>
    <div class="hero-subtitle">
        Classical Ayurveda Knowledge Search & Research Assistant
    </div>
    <p>
        प्राचीन आयुर्वेद ग्रंथों में श्लोक, मूल पाठ और उपलब्ध हिंदी अर्थ खोजें।
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# DATA CHECK
# --------------------------------------------------

if df.empty:
    st.error(
        "Corpus CSV नहीं मिला। कृपया V7 CSV को app.py के साथ "
        "GitHub repository के सही स्थान पर रखें।"
    )
    st.stop()

if "grantha" not in df.columns:
    st.error("CSV में 'grantha' column नहीं मिला।")
    st.stop()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("🔎 Search Filters")

grantha_list = sorted([
    str(item) for item in df["grantha"].dropna().unique()
    if str(item).strip()
])

selected_grantha = st.sidebar.selectbox(
    "Select Grantha",
    ["All Granthas"] + grantha_list
)

status_options = ["All Statuses"]

if "verification_status" in df.columns:
    statuses = sorted([
        str(item)
        for item in df["verification_status"].dropna().unique()
        if str(item).strip()
    ])
    status_options += statuses

selected_status = st.sidebar.selectbox(
    "Verification Status",
    status_options
)

st.sidebar.divider()
st.sidebar.caption("AYURSUTRA AI | Research Prototype")
st.sidebar.caption("Educational and research use only.")


# --------------------------------------------------
# METRICS
# --------------------------------------------------

total_records = len(df)

hindi_count = 0
if "hindi_meaning" in df.columns:
    hindi_count = (
        df["hindi_meaning"].astype(str).str.strip()
        .ne("").sum()
    )

col1, col2, col3 = st.columns(3)

col1.metric("Total Records", f"{total_records:,}")
col2.metric("Granthas", len(grantha_list))
col3.metric("Hindi Meanings", f"{hindi_count:,}")


# --------------------------------------------------
# FILTER DATA
# --------------------------------------------------

filtered_df = df.copy()

if selected_grantha != "All Granthas":
    filtered_df = filtered_df[
        filtered_df["grantha"].astype(str) == selected_grantha
    ]

if selected_status != "All Statuses":
    if "verification_status" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["verification_status"].astype(str)
            == selected_status
        ]


# --------------------------------------------------
# TABS
# --------------------------------------------------

search_tab, ai_tab, about_tab = st.tabs([
    "📚 Grantha Search",
    "🤖 AI Research Assistant",
    "ℹ️ About AYURSUTRA"
])


# --------------------------------------------------
# TAB 1: SEARCH
# --------------------------------------------------

with search_tab:
    st.subheader("Search Classical Ayurveda Texts")

    query = st.text_input(
        "अपना Search शब्द या विषय लिखें",
        placeholder="उदाहरण: ज्वर, दोष, अग्नि, निदान..."
    )

    search_button = st.button(
        "🔍 Search Granthas",
        use_container_width=True
    )

    if search_button:
        if not query.strip():
            st.warning("कृपया कोई शब्द लिखें।")
        else:
            results = search_corpus(filtered_df, query)

            st.session_state["last_query"] = query
            st.session_state["last_results"] = results

    if "last_results" in st.session_state:
        last_query = st.session_state.get("last_query", "")
        results = st.session_state["last_results"]

        st.divider()
        st.write(f"Search: **{last_query}**")
        st.write(f"Matching records: **{len(results)}**")

        if results.empty:
            st.warning(
                "कोई परिणाम नहीं मिला। देवनागरी शब्द से पुनः खोजें, "
                "जैसे 'ज्वर'।"
            )
        else:
            display_count = st.selectbox(
                "एक बार में कितने results दिखाएँ?",
                [10, 20, 50, 100],
                index=1
            )

            for number, (_, row) in enumerate(
                results.head(display_count).iterrows(), start=1
            ):
                show_result(row, number)

            csv_data = results.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "⬇️ Download Search Results CSV",
                data=csv_data,
                file_name="ayusutra_search_results.csv",
                mime="text/csv"
            )


# --------------------------------------------------
# TAB 2: AI RESEARCH ASSISTANT
# --------------------------------------------------

with ai_tab:
    st.subheader("🤖 AYURSUTRA AI Research Assistant")

    st.write(
        "यह सुविधा पहले संबंधित ग्रंथ रिकॉर्ड खोजती है। "
        "AI उत्तर के लिए hosted AyurParam API endpoint आवश्यक है।"
    )

    question = st.text_area(
        "अपना Ayurveda research question लिखें",
        placeholder="उदाहरण: चरक संहिता में ज्वर का वर्णन कहाँ मिलता है?",
        height=110
    )

    ask_button = st.button(
        "Generate Research Response",
        use_container_width=True
    )

    if ask_button:
        if not question.strip():
            st.warning("कृपया अपना प्रश्न लिखें।")
        else:
            research_results = search_corpus(filtered_df, question)

            if research_results.empty:
                st.warning(
                    "इस प्रश्न से संबंधित रिकॉर्ड नहीं मिला। "
                    "कोई छोटा Sanskrit या Hindi keyword डालकर देखें।"
                )
            else:
                st.markdown("### 📚 Retrieved Classical References")

                context_parts = []

                for number, (_, row) in enumerate(
                    research_results.head(5).iterrows(), start=1
                ):
                    grantha = get_value(row, "grantha")
                    original = get_value(row, "original_text")
                    hindi = get_value(row, "hindi_meaning")
                    source = get_value(row, "source_url")
                    status = get_value(row, "verification_status")

                    context_parts.append(
                        f"Reference {number}\n"
                        f"Grantha: {grantha}\n"
                        f"Original text: {original}\n"
                        f"Hindi meaning: {hindi}\n"
                        f"Verification: {status}\n"
                        f"Source: {source}"
                    )

                    show_result(row, number)

                endpoint = os.getenv("AYURPARAM_API_URL", "").strip()
                api_key = os.getenv("AYURPARAM_API_KEY", "").strip()

                if endpoint:
                    st.markdown("### 🧠 AyurParam AI Response")

                    prompt = f"""
You are AYURSUTRA AI, a classical Ayurveda research assistant.

Answer the user's question using only the supplied retrieved references.
Do not invent shlokas, meanings, citations, or sources.
If evidence is insufficient, clearly say so.
Do not diagnose diseases or prescribe treatment.
Explain in simple Hindi.

User question:
{question}

Retrieved references:
{"".join(context_parts)}
"""

                    headers = {
                        "Content-Type": "application/json"
                    }

                    if api_key:
                        headers["Authorization"] = f"Bearer {api_key}"

                    payload = {
                        "model": "ayurparam",
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are a careful Ayurveda research "
                                    "assistant. Never fabricate sources."
                                )
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        "temperature": 0.2,
                        "max_tokens": 900
                    }

                    try:
                        with st.spinner("AyurParam is generating response..."):
                            response = requests.post(
                                endpoint,
                                headers=headers,
                                json=payload,
                                timeout=120
                            )
                            response.raise_for_status()
                            response_data = response.json()

                        answer = response_data["choices"][0][
                            "message"
                        ]["content"]

                        st.success("AI response generated.")
                        st.markdown(answer)

                    except Exception as error:
                        st.error(
                            f"AI endpoint error: {error}"
                        )
                        st.info(
                            "ऊपर दिए गए retrieved references अभी भी "
                            "देखे और उपयोग किए जा सकते हैं।"
                        )
                else:
                    st.warning(
                        "AyurParam API endpoint अभी configure नहीं है। "
                        "इसलिए अभी केवल संबंधित मूल ग्रंथ references "
                        "दिखाए जा रहे हैं; AI-generated answer नहीं।"
                    )


# --------------------------------------------------
# TAB 3: ABOUT
# --------------------------------------------------

with about_tab:
    st.subheader("About AYURSUTRA AI")

    st.markdown("""
    **AYURSUTRA AI** एक classical Ayurveda knowledge search
    और research-support prototype है।

    इसकी मुख्य सुविधाएँ:

    - सात उपलब्ध आयुर्वेद ग्रंथों में खोज।
    - मूल संस्कृत पाठ देखना।
    - जहाँ उपलब्ध हो, हिंदी अर्थ देखना।
    - स्रोत और verification status देखना।
    - Search results को CSV में डाउनलोड करना।
    - Retrieved references के आधार पर AI research workflow।

    **Important Note**

    यह prototype शैक्षणिक और अनुसंधान उपयोग के लिए है।
    यह चिकित्सकीय निदान, व्यक्तिगत उपचार या prescription का
    विकल्प नहीं है।
    """)

    st.caption(
        f"Loaded corpus: {corpus_file} | Records: {total_records:,}"
    )

st.divider()

st.markdown(
    "<center>🌿 AYURSUTRA AI | Classical Ayurveda Knowledge Platform</center>",
    unsafe_allow_html=True
)
