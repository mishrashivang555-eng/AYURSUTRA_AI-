
import streamlit as st
import pandas as pd
from pathlib import Path
import re

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")

st.markdown("""<style>
.stApp {background:linear-gradient(160deg,#f3f8ef,#ffffff 55%,#e9f2e7);}
section[data-testid="stSidebar"] {background:#e5efe2;}
.hero {background:linear-gradient(120deg,#123d2c,#26734b);padding:30px 24px;border-radius:20px;color:white;margin-bottom:22px;}
.hero h1 {color:white;font-size:34px;margin:0;}
.hero p {color:#e0f0df;margin:8px 0 0;font-size:15px;}
.stTextInput input {border-radius:12px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:16px;border-color:#d7e5d5;}
</style>""", unsafe_allow_html=True)

AYURVEDA_SYNONYMS = {
    "vaman":["वमन","vamana","emesis","vomiting"],
    "vamana":["वमन","vaman","emesis","vomiting"],
    "emesis":["वमन","vaman","vamana","vomiting"],
    "vomiting":["वमन","vaman","vamana","emesis"],
    "वमन":["vaman","vamana","emesis","vomiting"],
    "jwara":["ज्वर","fever","ताप"],
    "ज्वर":["jwara","fever","ताप"],
    "fever":["ज्वर","jwara","ताप"],
    "atisara":["अतिसार","diarrhoea","diarrhea"],
    "अतिसार":["atisara","diarrhoea","diarrhea"],
    "kasa":["कास","cough"],
    "कास":["kasa","cough"],
    "cough":["कास","kasa"],
    "shwasa":["श्वास","श्वास रोग","dyspnea","breathlessness"],
    "श्वास":["shwasa","dyspnea","breathlessness"],
    "dyspnea":["श्वास","shwasa","breathlessness"],
    "raktapitta":["रक्तपित्त","bleeding disorder"],
    "रक्तपित्त":["raktapitta","bleeding disorder"]
}

def expand_search_terms(query):
    cleaned = query.strip().lower()
    terms = [cleaned]
    terms.extend(AYURVEDA_SYNONYMS.get(cleaned,[]))
    return list(dict.fromkeys(terms))

@st.cache_data
def load_data():
    path = Path(__file__).parent / "ayusutra_search_corpus_v4_charak_corrected.csv"
    return pd.read_csv(path)

@st.cache_data
def load_glossary():
    path = Path(__file__).parent / "hindi_glossary.csv"
    if path.exists():
        return pd.read_csv(path).fillna("")
    return pd.DataFrame(columns=["term","hindi_meaning"])

df = load_data()
glossary = load_glossary()

st.markdown("""<div class="hero"><h1>🌿 AYURSUTRA AI</h1><p>Explore Classical Ayurveda Wisdom • Grantha Search Prototype</p></div>""",unsafe_allow_html=True)

left,right = st.columns([2,1])

with left:
    query = st.text_input("🔎 Search Ayurvedic Knowledge",placeholder="वमन / Vaman / Emesis / ज्वर")

with right:
    granthas = ["All Granthas"] + sorted(df["grantha"].dropna().unique().tolist())
    selected = st.selectbox("📚 Select Grantha",granthas)

if query.strip():

    search_terms = expand_search_terms(query)
    text_column = df["original_text"].fillna("").astype(str)
    mask = pd.Series(False,index=df.index)

    for term in search_terms:
        mask = mask | text_column.str.contains(re.escape(term),case=False,regex=True,na=False)

    if selected != "All Granthas":
        mask = mask & (df["grantha"] == selected)

    results = df.loc[mask]

    st.markdown("### Search Results")
    st.success("Found " + str(len(results)) + " matching passages")
    st.caption("Search terms: " + " • ".join(search_terms))

    # Hindi glossary display
    if not glossary.empty:
        glossary_mask = glossary["term"].astype(str).str.lower().isin(
            [term.lower() for term in search_terms]
        )
        matched_glossary = glossary.loc[glossary_mask]

        if not matched_glossary.empty:
            st.markdown("### 📖 हिन्दी शब्दार्थ")
            for _, item in matched_glossary.iterrows():
                with st.container(border=True):
                    st.markdown("**" + str(item["term"]) + "**")
                    st.write(str(item["hindi_meaning"]))
                    st.caption("सामान्य शब्दार्थ — यह किसी विशेष श्लोक का सत्यापित अनुवाद नहीं है।")

    if len(results) == 0:
        st.info("No matching passage found. Try another keyword.")

    for _,row in results.head(100).iterrows():
        with st.container(border=True):

            st.markdown("**🌿 " + str(row.get("grantha","Unknown")) + "**")

            adhyaya_name = row.get("adhyaya_name","—")
            if pd.isna(adhyaya_name) or str(adhyaya_name).strip() == "":
                adhyaya_name = "—"

            st.markdown("**Adhyaya:** " + str(adhyaya_name))

            sthana = row.get("sthana","—")
            adhyaya_no = row.get("adhyaya_number","—")
            shloka_no = row.get("shloka_number","—")

            if pd.isna(sthana) or str(sthana).strip() == "":
                sthana = "—"
            if pd.isna(adhyaya_no) or str(adhyaya_no).strip() == "":
                adhyaya_no = "—"
            if pd.isna(shloka_no) or str(shloka_no).strip() == "":
                shloka_no = "—"

            a,b,c = st.columns(3)
            a.caption("Sthana: " + str(sthana))
            b.caption("Adhyaya No.: " + str(adhyaya_no))
            c.caption("Shloka No.: " + str(shloka_no))

            st.caption("XML ID: " + str(row.get("chapter_xml_id","—")))

            st.markdown("**Reference (from corpus metadata)**")

            ref_parts = [str(row.get("grantha","Unknown"))]

            if str(sthana) != "—":
                ref_parts.append(str(sthana))
            if str(adhyaya_no) != "—":
                ref_parts.append("Adhyaya " + str(adhyaya_no))
            if str(shloka_no) != "—":
                ref_parts.append("Shloka " + str(shloka_no))

            st.write(" • ".join(ref_parts))

            st.markdown("**Original Text (source record)**")
            st.write(str(row.get("original_text","")))

    if len(results) > 100:
        st.caption("Showing first 100 passages. Refine your search.")

else:
    st.markdown("### Welcome to the Grantha Library")
    st.write("Search Sanskrit, Hindi or English keywords to explore Ayurveda texts.")
    st.info("Try: वमन / Vaman / Emesis, ज्वर / Jwara / Fever, अतिसार / Atisara.")

st.divider()
st.caption("AYURSUTRA AI • Research Prototype • Content review pending.")
st.caption("Synonym expansion is a search aid, not verified clinical equivalence.")
st.caption("Hindi glossary entries are general word meanings, not verified verse translations.")
    
