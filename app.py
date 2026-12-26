import streamlit as st
import pandas as pd
import requests
import re
import math
from pathlib import Path

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AYURSUTRA AI",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE = Path(__file__).parent

# Prefer latest V9 corpus; use V8 only as fallback
CORPUS_FILES = [
    BASE / "ayusutra_search_corpus_v9_8_granthas.csv",
    BASE / "ayusutra_search_corpus_v8_8_granthas.csv"
]

DATA_PATH = next(
    (path for path in CORPUS_FILES if path.exists()),
    None
)

# =====================================================
# PREMIUM UI DESIGN
# =====================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        145deg,
        #071c17,
        #102b22 55%,
        #071710
    );
    color: #f3f5ec;
}

[data-testid="stSidebar"] {
    background: #0b211a;
    border-right: 1px solid #bd9b50;
}

h1, h2, h3 {
    color: #e5c779 !important;
}

p, label, .stMarkdown, .stCaption {
    color: #e5eadf;
}

div[data-testid="stMetric"] {
    background: #16372a;
    border: 1px solid #a98b48;
    padding: 18px;
    border-radius: 14px;
}

.stButton > button {
    background: linear-gradient(90deg, #b38b3d, #e4c879);
    color: #102219;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    min-height: 45px;
}

.stButton > button:hover {
    background: #f0d991;
    color: #071c17;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    background: #f5f5ed;
    color: #17291f;
    border-radius: 9px;
}

div[data-testid="stSelectbox"] div {
    border-radius: 8px;
}

.result-card {
    background: #143126;
    border: 1px solid #8e7846;
    border-radius: 14px;
    padding: 18px;
    margin: 12px 0;
}

.hero {
    background: linear-gradient(110deg, #173c2d, #244a35);
    border: 1px solid #c3a65e;
    border-radius: 18px;
    padding: 24px;
    margin-bottom: 20px;
}

.hero-title {
    color: #f0d58d;
    font-size: 34px;
    font-weight: 800;
}

.hero-sub {
    color: #e5eadf;
    font-size: 15px;
}

.small-note {
    color: #c7d5c8;
    font-size: 12px;
}

hr {
    border-color: #78683f;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# LOAD CORPUS
# =====================================================

@st.cache_data
def load_data(file_path):
    data = pd.read_csv(file_path)

    required_columns = [
        "original_text",
        "hindi_meaning",
        "grantha",
        "adhyaya_name",
        "shloka_number",
        "verification_status"
    ]

    for col in required_columns:
        if col not in data.columns:
            data[col] = ""

        data[col] = data[col].fillna("").astype(str)

    return data


if DATA_PATH is None:
    st.error(
        "Corpus file नहीं मिला। V9 या V8 CSV को app.py के "
        "साथ उसी folder में रखें।"
    )
    st.stop()

try:
    df = load_data(str(DATA_PATH))
except Exception as e:
    st.error(f"Corpus load नहीं हुआ: {e}")
    st.stop()


# =====================================================
# SEARCH ENGINE V2
# =====================================================

def normalize_text(text):
    text = str(text).lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def search_passages(question, data, max_results=50):

    q = normalize_text(question)

    if not q:
        return data.iloc[0:0]

    query_terms = list(dict.fromkeys(q.split()))

    # Topic expansion
    expanded_terms = []

    if "अग्नि" in q or "agni" in q:
        expanded_terms = [
            "अग्निरेव शरीरे पित्तान्तर्गतः",
            "कायाग्नि",
            "जठराग्नि",
            "धात्वाग्नि",
            "भूताग्नि",
            "पक्तिमपक्तिं",
            "पित्तान्तर्गतः"
        ]

    def calculate_score(row):

        original = normalize_text(
            row.get("original_text", "")
        )

        meaning = normalize_text(
            row.get("hindi_meaning", "")
        )

        score = 0

        # Exact phrase matching
        if q in original:
            score += 50

        if q in meaning:
            score += 40

        # Individual keyword matching
        matched_original = 0
        matched_meaning = 0

        for term in query_terms:

            if len(term) < 2:
                continue

            if term in original:
                score += 12
                matched_original += 1

            if term in meaning:
                score += 8
                matched_meaning += 1

        # Reward passages matching all query words
        valid_terms = len([
            term for term in query_terms if len(term) >= 2
        ])

        if valid_terms > 1:

            if matched_original == valid_terms:
                score += 20

            if matched_meaning == valid_terms:
                score += 15

        # Topic expansion
        for term in expanded_terms:

            if normalize_text(term) in original:
                score += 12

        # Important existing Agni reference
        if (
            ("अग्नि" in q or "agni" in q)
            and "अग्निरेव शरीरे पित्तान्तर्गतः" in original
        ):
            score += 40

        return score

    result = data.copy().reset_index(drop=True)

    result["relevance_score"] = result.apply(
        calculate_score,
        axis=1
    )

    # Remove irrelevant records
    result = result[
        result["relevance_score"] > 0
    ]

    if result.empty:
        return result

    # Sort within each Grantha
    result = result.sort_values(
        "relevance_score",
        ascending=False,
        kind="stable"
    )

    # Grantha-wise balanced selection
    groups = {
        name: group
        for name, group in result.groupby(
            "grantha",
            sort=False
        )
    }

    # If only one Grantha has matching results,
    # do not unnecessarily restrict its results.
    if len(groups) == 1:
        return result.head(max_results).reset_index(drop=True)

    # Distribute result slots across matching Granthas
    per_grantha_limit = max(
        1,
        math.ceil(max_results / len(groups))
    )

    balanced_parts = []

    for name, group in groups.items():
        balanced_parts.append(
            group.head(per_grantha_limit)
        )

    balanced = pd.concat(
        balanced_parts,
        ignore_index=True
    )

    # Restore global relevance ordering
    balanced = balanced.sort_values(
        "relevance_score",
        ascending=False,
        kind="stable"
    )

    return balanced.head(max_results).reset_index(drop=True)


# =====================================================
# HEADER
# =====================================================

st.markdown("""
<div class="hero">
    <div class="hero-title">🌿 AYURSUTRA AI</div>
    <div class="hero-sub">
        Classical Ayurveda Knowledge Search & Research Assistant
    </div>
    <p class="small-note">
        प्राचीन आयुर्वेदिक ग्रंथों का डिजिटल ज्ञान • Research Platform
    </p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# DASHBOARD
# =====================================================

m1, m2, m3 = st.columns(3)

m1.metric(
    "📚 Total Passages",
    f"{len(df):,}"
)

m2.metric(
    "📖 Classical Granthas",
    df["grantha"].nunique()
)

m3.metric(
    "🌿 Hindi Meanings",
    f"{(df['hindi_meaning'].str.strip() != '').sum():,}"
)

st.caption(f"Active corpus: {DATA_PATH.name}")

st.divider()


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("## 🌿 AYURSUTRA")

    st.caption("Knowledge Research Platform")

    st.divider()

    st.markdown("### Navigation")

    st.markdown("📚 Grantha Search")
    st.markdown("🤖 AyurParam Assistant")

    st.divider()

    st.markdown("### About")

    st.write("8 classical Ayurveda texts")
    st.write("Source-based knowledge retrieval")
    st.write("Sanskrit and Hindi content")

    st.divider()

    st.caption("Version 2.0 | Research Platform")


# =====================================================
# TABS
# =====================================================

tab1, tab2, tab3 = st.tabs([
    "📚 GRANTHA SEARCH",
    "🤖 AYURPARAM AI",
    "ℹ️ ABOUT PROJECT"
])


# =====================================================
# TAB 1: GRANTHA SEARCH
# =====================================================

with tab1:

    st.markdown("## 🔎 Search Classical Ayurveda")

    st.caption(
        "हिंदी, संस्कृत या English में विषय खोजें।"
    )

    col1, col2 = st.columns([3, 1])

    with col1:

        query = st.text_input(
            "अपना विषय या प्रश्न लिखें",
            placeholder="उदाहरण: अग्नि, ज्वर, ग्रहणी, वात",
            key="search_query"
        )

    with col2:

        granthas = ["All Granthas"] + sorted(
            df["grantha"].unique().tolist()
        )

        selected = st.selectbox(
            "Select Grantha",
            granthas
        )

    result_limit = st.selectbox(
        "Number of results",
        [50, 100, 200],
        index=0
    )

    if st.button(
        "🔍 SEARCH KNOWLEDGE",
        key="search_btn"
    ):
        st.session_state["run_search"] = True

    if (
        st.session_state.get("run_search", False)
        and query.strip()
    ):

        search_data = (
            df
            if selected == "All Granthas"
            else df[df["grantha"] == selected]
        )

        results = search_passages(
            query,
            search_data,
            max_results=result_limit
        )

        st.divider()

        st.markdown(
            f"### 📖 Search Results: {len(results)} passages"
        )

        if results.empty:

            st.warning(
                "संदर्भ नहीं मिला। दूसरा शब्द खोजें।"
            )

        else:

            # Grantha-wise result distribution
            with st.expander(
                "📊 Grantha-wise result distribution"
            ):

                distribution = (
                    results.groupby("grantha")
                    .size()
                    .reset_index(name="Matching passages")
                )

                st.dataframe(
                    distribution,
                    width="stretch",
                    hide_index=True
                )

            # Display results
            for i, (_, row) in enumerate(
                results.iterrows(),
                1
            ):

                with st.container(border=True):

                    st.markdown(
                        f"### {i}. {row['grantha']}"
                    )

                    a, b = st.columns(2)

                    a.write(
                        "**अध्याय:** "
                        + str(row["adhyaya_name"])
                    )

                    b.write(
                        "**श्लोक:** "
                        + str(row["shloka_number"])
                    )

                    st.caption(
                        "Verification: "
                        + str(row["verification_status"])
                    )

                    st.markdown(
                        "**📜 मूल संस्कृत पाठ**"
                    )

                    st.write(
                        row["original_text"]
                    )

                    if row["hindi_meaning"].strip():

                        st.markdown(
                            "**हिंदी अर्थ**"
                        )

                        st.write(
                            row["hindi_meaning"]
                        )

                    else:

                        st.info(
                            "इस passage का हिंदी अर्थ अभी उपलब्ध नहीं है।"
                        )

    elif st.session_state.get("run_search", False):

        st.info(
            "पहले search box में विषय लिखें।"
        )


# =====================================================
# TAB 2: AYURPARAM AI
# =====================================================

with tab2:

    st.markdown("## 🤖 AyurParam Assistant")

    st.caption(
        "संदर्भ-आधारित आयुर्वेदिक प्रश्नोत्तर"
    )

    question = st.text_area(
        "अपना प्रश्न लिखें",
        placeholder="आयुर्वेद में अग्नि का क्या कार्य है?",
        height=110,
        key="assistant_question"
    )

    try:

        api_url = str(
            st.secrets.get(
                "AYURPARAM_API_URL",
                ""
            )
        ).strip()

    except Exception:

        api_url = ""

    if api_url:

        st.success(
            "API URL configured"
        )

    else:

        st.warning(
            "AYURPARAM_API_URL Streamlit Secrets में सेट करें।"
        )

    if st.button(
        "✨ GENERATE ANSWER",
        type="primary",
        disabled=not (api_url and question.strip()),
        key="ask_btn"
    ):

        try:

            with st.spinner(
                "AyurParam संदर्भ खोज रहा है..."
            ):

                response = requests.post(
                    api_url.rstrip("/") + "/rag_ask",
                    json={
                        "question": question.strip()
                    },
                    timeout=90
                )

                response.raise_for_status()

                payload = response.json()

            st.divider()

            st.markdown(
                "### 🧠 AyurParam Response"
            )

            st.write(
                payload.get(
                    "answer",
                    "उत्तर उपलब्ध नहीं है।"
                )
            )

            verification = payload.get(
                "verification",
                "unspecified"
            )

            st.info(
                "Verification Status: "
                + str(verification)
            )

            draft = payload.get("model_draft")

            if draft:

                st.warning(
                    "असत्यापित Model Draft"
                )

                st.write(draft)

            sources = payload.get(
                "sources",
                []
            )

            st.markdown(
                "### 📚 Classical References"
            )

            if sources:

                for source in sources:

                    with st.container(border=True):

                        st.markdown(
                            "**"
                            + str(
                                source.get(
                                    "grantha",
                                    "Unknown"
                                )
                            )
                            + "**"
                        )

                        st.write(
                            "अध्याय:",
                            source.get("chapter", "—")
                        )

                        st.write(
                            "श्लोक:",
                            source.get("shloka", "—")
                        )

                        st.caption(
                            "Source review: "
                            + str(
                                source.get(
                                    "verification",
                                    "not_assessed"
                                )
                            )
                        )

                        st.write(
                            source.get("text", "")
                        )

            else:

                st.warning(
                    "इस उत्तर के साथ कोई source reference नहीं मिला।"
                )

        except requests.exceptions.Timeout:

            st.error(
                "API timeout. Colab server और tunnel check करें।"
            )

        except requests.exceptions.RequestException as e:

            st.error(
                f"API connection error: {e}"
            )

        except Exception as e:

            st.error(
                f"Unexpected error: {e}"
            )


# =====================================================
# TAB 3: ABOUT PROJECT
# =====================================================

with tab3:

    st.markdown(
        "## 🌿 About AYURSUTRA AI"
    )

    st.write(
        "AYURSUTRA AI एक research platform है जिसका उद्देश्य "
        "शास्त्रीय आयुर्वेदिक ग्रंथों में उपलब्ध ज्ञान को "
        "डिजिटल रूप में खोजने और संदर्भ सहित प्रस्तुत करने में सहायता करना है।"
    )

    st.markdown(
        "### Current Corpus"
    )

    counts = (
        df.groupby("grantha")
        .size()
        .reset_index(name="Passages")
    )

    st.dataframe(
        counts,
        width="stretch",
        hide_index=True
    )

    st.markdown(
        "### Important Research Note"
    )

    st.warning(
        "यह research platform है। सभी श्लोकों और अर्थों की "
        "विशेषज्ञ समीक्षा पूर्ण नहीं हुई है। इसे diagnosis या "
        "treatment के लिए उपयोग न करें।"
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.markdown(
    """
    <center>
        <span style='color:#d9bd76'>
            🌿 AYURSUTRA AI |
            Classical Knowledge • Digital Research
        </span>
    </center>
    """,
    unsafe_allow_html=True
)
