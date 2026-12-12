import streamlit as st
from streamlit_mic_recorder import speech_to_text
import pandas as pd
from pathlib import Path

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

@st.cache_data
def load_data():
    path = Path(__file__).parent / "ayusutra_search_corpus_v7_hindi_meaning.csv"
    return pd.read_csv(path)

df = load_data()

st.markdown("""<div class="hero"><h1>🌿 AYURSUTRA AI</h1><p>Explore Classical Ayurveda Wisdom • Grantha Search Prototype</p></div>""", unsafe_allow_html=True)

left, right = st.columns([7, 2])
with right:
    voice_text = speech_to_text(language="hi-IN", start_prompt="🎙️ MIC", stop_prompt="⏹️ STOP", just_once=True, use_container_width=True, key="voice_search")
with left:
    query = st.text_input("🔎 Search Ayurvedic Knowledge", value=voice_text or "", placeholder="वात, ज्वर, fever, vamana...")
granthas = ["All Granthas"] + sorted(df["grantha"].dropna().unique().tolist())
selected = st.selectbox("📚 Select Grantha", granthas)
if query.strip():
    q = query.strip().lower()
    aliases = {"jwar":["ज्वर","ज्वरः","बुखार","ताप","fever","pyrexia","jwara"],"jwara":["ज्वर","ज्वरः","बुखार","ताप","fever","pyrexia","jwar"],"fever":["ज्वर","ज्वरः","बुखार","ताप","jwar","jwara","pyrexia"],"pyrexia":["ज्वर","ज्वरः","बुखार","ताप","fever","jwar","jwara"],"वमन":["वमन","छर्दि","छर्द","vamana","vaman","vomiting"],"vamana":["वमन","छर्दि","छर्द","vaman","vomiting"],"vaman":["वमन","छर्दि","छर्द","vamana","vomiting"],"vomiting":["वमन","छर्दि","छर्द","vamana"],"pitta":["पित्त","पित्तम्"],"पित्त":["पित्त","पित्तम्","pitta"],"vata":["वात","वातः","वातेन"],"वात":["वात","वातः","वातेन","vata"],"kapha":["कफ","कफः"],"कफ":["कफ","कफः","kapha"]}
    terms = aliases.get(q,[q])
    search_text = df["original_text"].fillna("").astype(str) + " " + df.get("hindi_meaning",pd.Series("",index=df.index)).fillna("").astype(str)
    mask = search_text.apply(lambda x:any(term in x for term in terms))
    if selected != "All Granthas": mask = mask & (df["grantha"] == selected)
    results = df.loc[mask]
    st.markdown("### Search Results")
    st.success("Found " + str(len(results)) + " matching passages")
    if len(results) == 0: st.info("No matching passage found. Try another keyword.")
    for _, row in results.head(100).iterrows():
        with st.container(border=True):
            st.markdown("**🌿 " + str(row.get("grantha","Unknown")) + "**")
            st.markdown("**Adhyaya:** " + str(row.get("adhyaya_name","—")))
            st.write("Sthana: " + str(row.get("sthana","—")) + " | Shloka: " + str(row.get("shloka_number","—")))
            st.markdown("**Original Sanskrit Text**")
            st.write(str(row.get("original_text","")))
            meaning = row.get("hindi_meaning","")
            if pd.notna(meaning) and str(meaning).strip(): st.markdown("**Hindi Meaning**"); st.write(str(meaning))
else:
    st.markdown("### Welcome to the Grantha Library")
    st.write("Search Sanskrit, Hindi or English keywords using the microphone or search box.")

st.divider()
st.caption("AYURSUTRA AI • Research Prototype • 7 represented grantha entries; Bhavaprakasha is partial. Content review pending.")
