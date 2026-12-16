
import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")

BASE = Path(__file__).parent
DATA_PATH = BASE / "ayusutra_search_corpus_v8_8_granthas.csv"

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH)
    for col in ["original_text", "hindi_meaning"]:
        if col not in data.columns:
            data[col] = ""
        data[col] = data[col].fillna("").astype(str)
    return data

df = load_data()

st.title("🌿 AYURSUTRA AI")
st.caption("Classical Ayurveda Knowledge Search & Research Assistant")
st.success(f"Corpus: {len(df):,} passages | {df['grantha'].nunique()} Granthas")

query = st.text_input("🔎 आयुर्वेदिक विषय खोजें", placeholder="अग्नि, ज्वर, ग्रहणी, वात")

options = ["All Granthas"] + sorted(df["grantha"].dropna().unique().tolist())
selected = st.selectbox("📚 ग्रंथ चुनें", options)

def search_rag(question, data):
    q = question.strip().lower()
    if not q:
        return data.iloc[0:0]

    terms = [q]

    if "अग्नि" in q or "agni" in q:
        terms += [
            "अग्निरेव शरीरे पित्तान्तर्गतः",
            "कायाग्नि", "जठराग्नि",
            "धात्वाग्नि", "भूताग्नि",
            "पक्तिमपक्तिं", "पित्तान्तर्गतः"
        ]

    def score(row):
        text = row["original_text"].lower()
        meaning = row["hindi_meaning"].lower()
        value = 20 if q in text else 0
        value += 12 if q in meaning else 0

        for term in terms[1:]:
            if term.lower() in text:
                value += 15

        if "अग्नि" in q and "अग्निरेव शरीरे पित्तान्तर्गतः" in text:
            value += 100

        if "अग्नि" in q:
            if "अग्निवेश" in text or "अग्निमन्थ" in text:
                value -= 10

        return value

    result = data.copy()
    result["relevance_score"] = result.apply(score, axis=1)
    result = result[result["relevance_score"] > 0]

    return result.sort_values(
        "relevance_score", ascending=False
    ).head(20)

if query.strip():
    search_data = df
    if selected != "All Granthas":
        search_data = df[df["grantha"] == selected]

    results = search_rag(query, search_data)

    st.subheader("📖 Search Results")
    st.write(f"Found {len(results)} relevant passages")

    if results.empty:
        st.info("संदर्भ नहीं मिला। दूसरा शब्द खोजें।")

    for _, row in results.iterrows():
        with st.container(border=True):
            st.markdown(f"### {row.get('grantha', 'Unknown')}")
            st.write("अध्याय:", row.get("adhyaya_name", "—"))
            st.write("श्लोक:", row.get("shloka_number", "—"))
            st.write("Verification:", row.get("verification_status", "not_assessed"))
            st.markdown("**मूल संस्कृत पाठ**")
            st.write(row["original_text"])

            if row["hindi_meaning"].strip():
                st.markdown("**हिंदी अर्थ**")
                st.write(row["hindi_meaning"])
            else:
                st.info("हिंदी अर्थ उपलब्ध नहीं है।")

else:
    st.info("हिंदी, संस्कृत या अंग्रेजी में विषय खोजें।")

st.divider()
st.caption("AYURSUTRA AI | Research Prototype | Content review pending.")
