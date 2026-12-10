import streamlit as st
import pandas as pd
from pathlib import Path
import re

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")

st.markdown("""<style>
.stApp {background: linear-gradient(160deg,#f3f8ef,#ffffff 55%,#e9f2e7);}
section[data-testid="stSidebar"] {background:#e5efe2;}
.hero {background:linear-gradient(120deg,#123d2c,#26734b);padding:30px 24px;border-radius:20px;color:white;margin-bottom:22px;}
.hero h1 {color:white;font-size:34px;margin:0;}
.hero p {color:#e0f0df;margin:8px 0 0;font-size:15px;}
.stTextInput input {border-radius:12px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:16px;border-color:#d7e5d5;}
</style>""", unsafe_allow_html=True)

# Search aliases: these broaden retrieval; they do not assert that every
# passage is clinically equivalent or that an AI-generated meaning is verified.
AYURVEDA_SYNONYMS = {
    "vaman": ["वमन", "vamana", "emesis", "vomiting"],
    "vamana": ["वमन", "vaman", "emesis", "vomiting"],
    "emesis": ["वमन", "vaman", "vamana", "vomiting"],
    "vomiting": ["वमन", "vaman", "vamana", "emesis"],
    "वमन": ["vaman", "vamana", "emesis", "vomiting"],
    "jwara": ["ज्वर", "fever", "ताप"],
    "ज्वर": ["jwara", "fever", "ताप"],
    "fever": ["ज्वर", "jwara", "ताप"],
    "atisara": ["अतिसार", "diarrhoea", "diarrhea"],
    "अतिसार": ["atisara", "diarrhoea", "diarrhea"],
    "kasa": ["कास", "cough"],
    "कास": ["kasa", "cough"],
    "cough": ["कास", "kasa"],
    "shwasa": ["श्वास", "श्वास रोग", "dyspnea", "breathlessness"],
    "श्वास": ["shwasa", "dyspnea", "breathlessness"],
    "dyspnea": ["श्वास", "shwasa", "breathlessness"],
    "raktapitta": ["रक्तपित्त", "bleeding disorder"],
    "रक्तपित्त": ["raktapitta", "bleeding disorder"],
}

def expand_search_terms(query):
    cleaned = query.strip().lower()
    terms = [cleaned]
    terms.extend(AYURVEDA_SYNONYMS.get(cleaned, []))
    # Remove duplicates while preserving order.
    return list(dict.fromkeys(term for term in terms if term))

@st.cache_data
def load_data():
    path = Path(__file__).parent / "ayusutra_search_corpus_v4_charak_corrected.csv"
    return pd.read_csv(path)

df = load_data()

st.markdown("""<div class="hero"><h1>🌿 AYURSUTRA AI</h1><p>Explore Classical Ayurveda Wisdom • Grantha Search Prototype</p></div>""", unsafe_allow_html=True)

left, right = st.columns([2, 1])
with left:
    query = st.text_input("🔎 Search Ayurvedic Knowledge", placeholder="Search: वमन, Vaman, Emesis, ज्वर...")
with right:
    granthas = ["All Granthas"] + sorted(df["grantha"].dropna().unique().tolist())
    selected = st.selectbox("📚 Select Grantha", granthas)

if query.strip():
    search_terms = expand_search_terms(query)
    text_column = df["original_text"].fillna("").astype(str)
    mask = pd.Series(False, index=df.index)
    for term in search_terms:
        mask = mask | text_column.str.contains(re.escape(term), case=False, regex=True, na=False)

    if selected != "All Granthas":
        mask = mask & (df["grantha"] == selected)

    results = df.loc[mask]
    st.markdown("### Search Results")
    st.success("Found " + str(len(results)) + " matching passages")
    st.caption("Search terms used: " + " • ".join(search_terms))

    if len(results) == 0:
        st.info("No matching passage found. Try another keyword.")
    for _, row in results.head(100).iterrows():
        with st.container(border=True):
            st.markdown("**🌿 " + str(row.get("grantha", "Unknown")) + "**")
            adhyaya_name = row.get("adhyaya_name", "—")
            if pd.isna(adhyaya_name) or str(adhyaya_name).strip() == "":
                adhyaya_name = "—"
            st.markdown("**Adhyaya:** " + str(adhyaya_name))

            sthana = row.get("sthana", "—")
            adhyaya_no = row.get("adhyaya_number", "—")
            shloka_no = row.get("shloka_number", "—")
            for variable_name, value in [("sthana", sthana), ("adhyaya_no", adhyaya_no), ("shloka_no", shloka_no)]:
                if pd.isna(value) or str(value).strip() == "":
                    if variable_name == "sthana":
                        sthana = "—"
                    elif variable_name == "adhyaya_no":
                        adhyaya_no = "—"
                    else:
                        shloka_no = "—"

            a, b, c = st.columns(3)
            a.caption("Sthana: " + str(sthana))
            b.caption("Adhyaya No.: " + str(adhyaya_no))
            c.caption("Shloka No.: " + str(shloka_no))

            st.caption("XML ID: " + str(row.get("chapter_xml_id", "—")))
            st.markdown("**Reference (from corpus metadata)**")
            ref_parts = [str(row.get("grantha", "Unknown"))]
            if str(sthana) != "—":
                ref_parts.append(str(sthana))
            if str(adhyaya_no) != "—":
                ref_parts.append("Adhyaya " + str(adhyaya_no))
            if str(shloka_no) != "—":
                ref_parts.append("Shloka " + str(shloka_no))
            st.write(" • ".join(ref_parts))

            st.markdown("**Original Text (source record)**")
            st.write(str(row.get("original_text", "")))

    if len(results) > 100:
        st.caption("Showing first 100 passages. Refine your search for more focused results.")
else:
    st.markdown("### Welcome to the Grantha Library")
    st.write("Search Sanskrit, Hindi or English keywords to explore passages from the available Ayurveda texts.")
    st.info("Try: वमन / Vaman / Emesis, ज्वर / Jwara / Fever, अतिसार / Atisara.")

st.divider()
st.caption("AYURSUTRA AI • Research Prototype • 7 represented grantha entries; Bhavaprakasha is partial. Content review pending.")
st.caption("Synonym expansion is a search aid, not a verified clinical equivalence. Hindi meanings are not supplied unless present in a verified source.")
    
