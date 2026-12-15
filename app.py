import os
import re
import unicodedata
from io import BytesIO

import pandas as pd
import requests
import streamlit as st

# AYURSUTRA AI V10.1 - Search + Reference + Available Hindi Meaning

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")

REPO = "https://raw.githubusercontent.com/mishrashivang555-eng/AYURSUTRA_AI-/main/"
V9_FILE = "ayusutra_search_corpus_v9_8_granthas.csv"
V8_FILE = "ayusutra_search_corpus_v8_8_granthas.csv"
MAP_FILE = "agni_grahani_query_mapping_v1.csv"

st.markdown("""
<style>
.stApp {background:#edf5ed;color:#183b2b}
.block-container {max-width:1250px;padding-top:1.5rem}
.hero {background:linear-gradient(100deg,#174d35,#43845b);padding:24px;border-radius:14px;text-align:center;color:white;margin-bottom:20px}
.hero h1 {color:white;margin:0;font-size:34px}
.hero p {color:#e5f5e9;margin:8px 0 0}
div[data-testid="stMetric"] {background:white;border:1px solid #d4e5d6;padding:12px;border-radius:10px}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>🌿 AYURSUTRA AI</h1>
<p>Classical Ayurveda Knowledge Search & Research Assistant</p>
</div>
""", unsafe_allow_html=True)
st.caption("Educational research prototype for exploring classical Ayurveda texts using evidence retrieval and AI-assisted explanations.")

def setting(key, default=""):
    try:
        value = st.secrets.get(key, default)
        if value:
            return str(value)
        nested = {"AYURPARAM_API_URL":"api_url","AYURPARAM_MODEL":"model","AYURPARAM_API_KEY":"api_key"}
        if key in nested:
            value = st.secrets.get("ayurparam", {}).get(nested[key], default)
            if value:
                return str(value)
    except Exception:
        pass
    return os.getenv(key, default)

def normalize(value):
    value = unicodedata.normalize("NFC", str(value))
    return re.sub(r"\s+", " ", value).strip().lower()

def clean(value):
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()

def read_remote_csv(filename):
    response = requests.get(REPO + filename, timeout=90)
    response.raise_for_status()
    return pd.read_csv(BytesIO(response.content), dtype=str).fillna("")

@st.cache_data(show_spinner="Loading Ayurveda knowledge corpus...")
def load_corpus():
    errors = []
    for filename in [V9_FILE, V8_FILE]:
        try:
            return read_remote_csv(filename), filename
        except Exception as error:
            errors.append(f"{filename}: {error}")
    return pd.DataFrame(), " | ".join(errors)

@st.cache_data(show_spinner="Loading curated mapping...")
def load_mapping():
    try:
        return read_remote_csv(MAP_FILE), ""
    except Exception as error:
        return pd.DataFrame(), str(error)

df, corpus_source = load_corpus()
mapping_df, mapping_error = load_mapping()
if df.empty:
    st.error("Knowledge corpus load nahi hua.")
    st.code(str(corpus_source))
    st.stop()

def find_column(candidates):
    cols = {str(col).strip().lower(): col for col in df.columns}
    for name in candidates:
        if name.lower() in cols:
            return cols[name.lower()]
    return None

grantha_col = find_column(["grantha","granth","text_name"])
original_col = find_column(["original_text","mula_text","shloka","text"])
hindi_col = find_column(["hindi_meaning","hindi_translation","hindi"])
english_col = find_column(["english_meaning","english_translation"])
sthana_col = find_column(["sthana","khanda","section"])
adhyaya_col = find_column(["adhyaya_name","adhyaya","chapter"])
shloka_col = find_column(["shloka_number","verse_number"])
status_col = find_column(["verification_status","review_status"])
record_id_col = find_column(["record_id"])

if grantha_col is None or original_col is None:
    st.error("Required grantha/original_text columns missing.")
    st.write(list(df.columns))
    st.stop()

def row_value(row, column):
    return "" if column is None else clean(row.get(column, ""))

st.success("Knowledge corpus loaded: " + ("V9" if V9_FILE in str(corpus_source) else "V8"))
c1,c2,c3 = st.columns(3)
c1.metric("Total Records", f"{len(df):,}")
c2.metric("Total Granthas", df[grantha_col].nunique())
c3.metric("Corpus Version", "V9" if V9_FILE in str(corpus_source) else "V8")

st.sidebar.title("🌿 AYURSUTRA AI")
st.sidebar.caption("Classical Knowledge Database")
granthas = sorted(df[grantha_col].dropna().astype(str).unique().tolist())
selected_grantha = st.sidebar.selectbox("Select Grantha", ["All Granthas"] + granthas)
working_df = df.copy()
if selected_grantha != "All Granthas":
    working_df = working_df[working_df[grantha_col].astype(str) == selected_grantha]
if status_col:
    statuses = sorted(working_df[status_col].dropna().astype(str).unique().tolist())
    selected_status = st.sidebar.selectbox("Verification Status", ["All Statuses"] + statuses)
    if selected_status != "All Statuses":
        working_df = working_df[working_df[status_col].astype(str) == selected_status]
st.sidebar.metric("Filtered Records", f"{len(working_df):,}")
if st.sidebar.button("Refresh Corpus"):
    st.cache_data.clear()
    st.rerun()

# Common transliteration and spelling variants. These expand the query only;
# the displayed Sanskrit source always comes from the corpus.
TERM_ALIASES = {
    "agni": ["अग्नि", "अग्नि", "अग्नि"],
    "jathragni": ["जठराग्नि", "जठराग्नि", "जाठराग्नि"],
    "jatharagni": ["जठराग्नि", "जाठराग्नि"],
    "mandagni": ["मन्दाग्नि", "मंदाग्नि"],
    "manda agni": ["मन्दाग्नि", "मंदाग्नि"],
    "vishamagni": ["विषमाग्नि"],
    "tikshnagni": ["तीक्ष्णाग्नि"],
    "grahani": ["ग्रहणी"],
    "jwara": ["ज्वर"],
    "dosha": ["दोष"],
    "ama": ["आम"],
}
STOP_WORDS = {
    "kya","hai","hain","ka","ki","ke","ko","se","aur","mein","me","batao","samjhao",
    "what","is","the","of","explain","meaning","define","please",
    "क्या","है","हैं","का","की","के","को","से","और","में","बताओ","समझाओ","अर्थ","क्या"
}

def expand_terms(query):
    q = normalize(query)
    tokens = [t for t in re.findall(r"[\w]+", q) if len(t) > 1 and t not in STOP_WORDS]
    expanded = []
    for token in tokens:
        expanded.append(token)
        for key, aliases in TERM_ALIASES.items():
            if token == key or token.replace(" ", "") == key.replace(" ", ""):
                expanded.extend(aliases)
    # Keep meaningful multiword aliases if directly typed.
    for key, aliases in TERM_ALIASES.items():
        if key in q:
            expanded.extend(aliases)
    # Remove duplicates while preserving order.
    return list(dict.fromkeys([normalize(x) for x in expanded if normalize(x)]))

def search_corpus(query, data, limit=100):
    terms = expand_terms(query)
    if not terms:
        return data.iloc[0:0].copy()
    columns = [grantha_col, original_col, hindi_col, english_col, sthana_col, adhyaya_col]
    columns = [col for col in columns if col is not None]
    scores = pd.Series(0, index=data.index, dtype="int64")
    for term in terms:
        for col in columns:
            matches = data[col].astype(str).map(normalize).str.contains(re.escape(term), regex=True, na=False)
            scores += matches.astype(int)
    found = data.loc[scores > 0].copy()
    if found.empty:
        return found
    found["_score"] = scores[scores > 0]
    return found.sort_values("_score", ascending=False).head(limit)

def retrieve_context(question, data, limit=6):
    return search_corpus(question, data, limit=limit)

def dataframe_to_passages(data):
    passages = []
    for _, row in data.iterrows():
        passages.append({
            "grantha": row_value(row, grantha_col),
            "sthana": row_value(row, sthana_col),
            "adhyaya": row_value(row, adhyaya_col),
            "shloka": row_value(row, shloka_col),
            "record_id": row_value(row, record_id_col),
            "text": row_value(row, original_col),
            "hindi": row_value(row, hindi_col),
            "english": row_value(row, english_col),
            "status": row_value(row, status_col)
        })
    return passages

QUERY_ALIASES = {
    "manda agni": ["manda agni","mandagni","मन्दाग्नि","मंदाग्नि"],
    "vishamagni": ["vishamagni","vishama agni","विषमाग्नि"],
    "tikshnagni": ["tikshnagni","tikshna agni","तीक्ष्णाग्नि"],
    "grahani aur agni": ["grahani aur agni","grahani","ग्रहणी"],
    "agni deepana": ["agni deepana","deepana","दीपन","अग्निदीपन"],
    "dhatu pachan": ["dhatu pachan","धातुपाक","धातु पाक"],
    "agni ka pachan": ["agni ka pachan","digestion by agni","पाचन क्रिया"],
    "agni ke prakar": ["agni ke prakar","types of agni","अग्नि के प्रकार"],
    "agni": ["agni kya hai","agni","अग्नि","जठराग्नि","jathragni","jatharagni"]
}

def identify_topic(question):
    q = normalize(question)
    for topic, aliases in QUERY_ALIASES.items():
        if any(normalize(alias) in q for alias in aliases):
            return topic
    return None

def retrieve_curated(question):
    topic = identify_topic(question)
    if topic is None or mapping_df.empty:
        return None
    required = ["query_topic","record_id","grantha","adhyaya_name","shloka_number","original_text"]
    if not all(col in mapping_df.columns for col in required):
        return None
    selected = mapping_df[mapping_df["query_topic"].astype(str).map(normalize) == normalize(topic)]
    selected = selected.drop_duplicates(subset=["record_id"])
    passages = []
    for _, row in selected.head(10).iterrows():
        rid = clean(row.get("record_id",""))
        source_rows = pd.DataFrame()
        if record_id_col is not None:
            source_rows = df[df[record_id_col].astype(str).str.strip() == rid].head(1)
        if not source_rows.empty:
            source = source_rows.iloc[0]
            hindi_value = row_value(source, hindi_col)
            english_value = row_value(source, english_col)
            sthana_value = row_value(source, sthana_col)
            status_value = row_value(source, status_col)
        else:
            hindi_value, english_value, sthana_value, status_value = "", "", "", ""
        passages.append({
            "grantha": clean(row.get("grantha","")),
            "sthana": sthana_value,
            "adhyaya": clean(row.get("adhyaya_name","")),
            "shloka": clean(row.get("shloka_number","")),
            "record_id": rid,
            "text": clean(row.get("original_text","")),
            "hindi": hindi_value,
            "english": english_value,
            "status": status_value or clean(row.get("mapping_status",""))
        })
    return passages or None

def ayurparam_generate(question, passages):
    api_url = setting("AYURPARAM_API_URL","").strip()
    model = setting("AYURPARAM_MODEL","ayurparam").strip()
    api_key = setting("AYURPARAM_API_KEY","").strip()
    if not api_url:
        return None, "AyurParam API URL missing in Streamlit Secrets."
    if not passages:
        return None, "Relevant classical evidence nahi mila."
    evidence = []
    for i,p in enumerate(passages[:6],1):
        evidence.append(
            f"[{i}] Grantha: {p.get('grantha','')}\n"
            f"Sthana: {p.get('sthana','')}\nAdhyaya: {p.get('adhyaya','')}\n"
            f"Shloka: {p.get('shloka','')}\nOriginal text: {p.get('text','')}\n"
            f"Hindi meaning: {p.get('hindi','')}\nEnglish meaning: {p.get('english','')}"
        )
    prompt = f"""You are an Ayurveda classical-text research assistant.
Answer in clear Hindi. Use ONLY the supplied classical evidence.
Do not invent Sanskrit verses, references, translations, dosage or treatment recommendations.
Mention supplied Grantha and Adhyaya references. If evidence is insufficient, say so.
This is educational research, not personal medical advice.

QUESTION:
{question}

RETRIEVED CLASSICAL EVIDENCE:
{chr(10).join(evidence)}

Give a concise, evidence-based Hindi explanation."""
    headers = {"Content-Type":"application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        response = requests.post(api_url, headers=headers, json={
            "model":model,"prompt":prompt,"max_tokens":500,"temperature":0.1
        }, timeout=120)
        response.raise_for_status()
        choices = response.json().get("choices",[])
        if not choices:
            return None, "AyurParam returned no choices."
        answer = choices[0].get("text","").strip()
        return (answer,None) if answer else (None,"AyurParam returned an empty answer.")
    except Exception as error:
        return None, str(error)

def show_passage(passage, number=None):
    title = passage.get("grantha","Unknown Grantha")
    if number:
        title = f"{number}. {title}"
    with st.container(border=True):
        st.markdown(f"#### {title}")
        location = [x for x in [passage.get("sthana"),passage.get("adhyaya"),
                                ("Shloka "+passage["shloka"]) if passage.get("shloka") else ""] if x]
        if location:
            st.caption(" | ".join(location))
        st.markdown("**Original Sanskrit Text**")
        st.write(passage.get("text") or "Not available")
        if passage.get("hindi"):
            st.markdown("**Hindi Meaning**")
            st.write(passage["hindi"])
        else:
            st.caption("Hindi meaning: Is record mein Hindi meaning available nahi hai; translation invent nahi kiya gaya.")
        if passage.get("english"):
            st.markdown("**English Meaning**")
            st.write(passage["english"])
        if passage.get("status"):
            st.caption("Verification: " + passage["status"])
        if passage.get("record_id"):
            st.caption("Record ID: " + passage["record_id"])

tab_search, tab_ai, tab_about = st.tabs(["🔎 Knowledge Search","🤖 AYURSUTRA AI Assistant","📚 About Project"])

with tab_search:
    st.subheader("Classical Ayurveda Knowledge Search")
    query = st.text_input("Search Sanskrit term, disease or keyword", placeholder="Example: agni kya hai, jathragni, jwara, dosha")
    if st.button("Search Knowledge", type="primary"):
        if not query.strip():
            st.warning("Search keyword enter karein.")
        else:
            results = search_corpus(query, working_df)
            st.write(f"### Results: {len(results)}")
            if results.empty:
                st.warning("No matching records found. Sanskrit term ya common transliteration try karein.")
            else:
                for number, passage in enumerate(dataframe_to_passages(results),1):
                    show_passage(passage,number)
                st.download_button("Download Search Results CSV",
                    data=results.drop(columns=["_score"],errors="ignore").to_csv(index=False).encode("utf-8-sig"),
                    file_name="ayursutra_search_results.csv",mime="text/csv")

with tab_ai:
    st.subheader("🤖 Evidence-Based Research Assistant")
    st.write("Hindi ya English mein Ayurveda ka question poochhein. System classical passages retrieve karke AyurParam se explanation generate karega.")
    question = st.text_area("Your question",placeholder="Jathragni kya hoti hai?",height=110)
    if st.button("Find Evidence & Generate Answer",type="primary"):
        if not question.strip():
            st.warning("Pehle question enter karein.")
        else:
            with st.spinner("Classical evidence retrieve ho raha hai..."):
                passages = retrieve_curated(question)
                if not passages:
                    passages = dataframe_to_passages(retrieve_context(question,working_df,limit=6))
            if not passages:
                st.warning("Is question ke liye relevant evidence nahi mila. Sanskrit term ya Grantha keyword ke saath try karein.")
            else:
                st.success(f"{len(passages)} classical evidence passages retrieved.")
                with st.spinner("AyurParam answer generate kar raha hai..."):
                    answer,error = ayurparam_generate(question,passages)
                st.markdown("### AyurParam Explanation")
                if answer:
                    st.write(answer)
                else:
                    st.warning("AyurParam response unavailable. Retrieved original evidence neeche diya gaya hai.")
                    if error:
                        st.caption(error)
                st.markdown("### Source References")
                for p in passages:
                    st.markdown(f"- **{p.get('grantha','')}** — {p.get('sthana','')} — {p.get('adhyaya','')} — Shloka {p.get('shloka','')}")
                with st.expander("View Original Classical Evidence"):
                    for number,p in enumerate(passages,1):
                        show_passage(p,number)

with tab_about:
    st.subheader("About AYURSUTRA AI")
    st.write("""
    AYURSUTRA AI is an educational research prototype for exploring digitized classical Ayurveda literature.

    **Core features**
    - Multi-grantha knowledge corpus
    - Hindi, English and transliterated keyword search
    - Grantha-wise filtering
    - Original Sanskrit text and available translations
    - Evidence retrieval and AyurParam AI-assisted explanation
    - Source references and CSV export

    **Research limitations**
    - Retrieval is keyword-based, not semantic embedding-based.
    - Hindi translations may be missing for some records; missing meanings are not generated as verified translations.
    - AI output requires verification against original texts.
    - This is not a diagnostic or treatment system.

    **Version:** V10.1
    """)
    st.caption("AYURSUTRA AI — Classical Ayurveda Knowledge Search & Research Assistant")

st.divider()
st.caption("Educational and research use only. Verify classical references before academic or clinical use.")
