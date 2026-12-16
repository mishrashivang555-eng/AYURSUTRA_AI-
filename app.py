
import streamlit as st
import pandas as pd
import requests
from pathlib import Path

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")

DATA_PATH = Path(__file__).parent / "ayusutra_search_corpus_v8_8_granthas.csv"

@st.cache_data
def load_data():
    d = pd.read_csv(DATA_PATH)
    for c in ["original_text", "hindi_meaning"]:
        if c not in d.columns:
            d[c] = ""
        d[c] = d[c].fillna("").astype(str)
    return d

df = load_data()
st.title("🌿 AYURSUTRA AI")
st.caption("Classical Ayurveda Knowledge Search & Research Assistant")
st.success(f"{len(df):,} passages | {df.grantha.nunique()} Granthas")

tab1, tab2 = st.tabs(["📚 Grantha Search", "🤖 AyurParam Assistant"])

with tab1:
    q = st.text_input("आयुर्वेदिक विषय खोजें")
    grantha = st.selectbox("ग्रंथ चुनें", ["All Granthas"] + sorted(df.grantha.dropna().unique().tolist()))
    if q.strip():
        d = df if grantha == "All Granthas" else df[df.grantha == grantha]
        terms = [q.strip().lower()]
        if "अग्नि" in q:
            terms += ["अग्निरेव शरीरे पित्तान्तर्गतः", "कायाग्नि", "जठराग्नि", "भूताग्नि", "धात्वाग्नि"]
        d = d.copy()
        d["score"] = d.apply(lambda r: sum(15 for t in terms if t in r.original_text.lower()) + (5 if q.lower() in r.hindi_meaning.lower() else 0), axis=1)
        d = d[d.score > 0].sort_values("score", ascending=False).head(20)
        st.write(f"परिणाम: {len(d)}")
        for _, r in d.iterrows():
            with st.container(border=True):
                st.markdown("**" + str(r.grantha) + "**")
                st.write("अध्याय:", r.get("adhyaya_name", "—"), "| श्लोक:", r.get("shloka_number", "—"))
                st.write("समीक्षा स्थिति:", r.get("verification_status", "not_assessed"))
                st.write(r.original_text)
                if r.hindi_meaning.strip():
                    st.write("हिंदी अर्थ:", r.hindi_meaning)

with tab2:
    st.subheader("AyurParam संदर्भ-आधारित प्रश्नोत्तर")
    question = st.text_area("अपना प्रश्न लिखें")
    try:
        api_url = st.secrets.get("AYURPARAM_API_URL", "").strip()
    except Exception:
        api_url = ""
    if not api_url:
        st.warning("Streamlit Secrets में AYURPARAM_API_URL सेट करना बाकी है।")
    elif st.button("उत्तर प्राप्त करें", disabled=not question.strip()):
        try:
            with st.spinner("उत्तर तैयार हो रहा है..."):
                res = requests.post(api_url.rstrip("/") + "/rag_ask", json={"question": question}, timeout=90)
                res.raise_for_status()
                data = res.json()
            st.write(data.get("answer", "उत्तर उपलब्ध नहीं।"))
            st.caption("स्थिति: " + str(data.get("verification", "unspecified")))
            if data.get("model_draft"):
                st.warning("असत्यापित AyurParam मसौदा: " + str(data["model_draft"]))
            for s in data.get("sources", []):
                with st.container(border=True):
                    st.write(s.get("grantha"), "|", s.get("chapter"), "|", s.get("shloka"))
                    st.caption("समीक्षा: " + str(s.get("verification", "not_assessed")))
                    st.write(s.get("text", ""))
        except Exception as e:
            st.error("API connection failed: " + str(e))

st.divider()
st.caption("Research prototype | Content review pending | चिकित्सा सलाह का विकल्प नहीं।")
