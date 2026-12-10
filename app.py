import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")
st.title("🌿 AYURSUTRA AI")
st.caption("Ayurvedic Grantha Search Prototype")

@st.cache_data
def load_data():
    path = Path(__file__).parent / "ayusutra_search_corpus_v2.csv"
    return pd.read_csv(path)

df = load_data()
granthas = ["All"] + sorted(df["grantha"].dropna().unique().tolist())
selected_grantha = st.selectbox("Select Grantha", granthas)
query = st.text_input("Search Sanskrit / Hindi / English", placeholder="वमन, पित्त, वात, vamana")

if query.strip():
    mask = df["original_text"].fillna("").str.contains(query.strip(), case=False, regex=False)
else:
    mask = pd.Series(False, index=df.index)

if selected_grantha != "All":
    mask = mask & (df["grantha"] == selected_grantha)

results = df.loc[mask].copy()
st.subheader("Total matching passages: " + str(len(results)))

if len(results) > 0:
    for _, row in results.head(100).iterrows():
        with st.container(border=True):
            st.markdown("**" + str(row.get("grantha", "Unknown")) + "**")
            st.write("Sthana:", row.get("sthana", "Not available"))
            st.write("Adhyaya:", row.get("adhyaya_name", "Not available"))
            st.write("Adhyaya Number:", row.get("adhyaya_number", "Not available"))
            st.write("Shloka Number:", row.get("shloka_number", "Not available"))
            st.write("Source ID:", row.get("source_xml_id", "Not available"))
            st.markdown("**Original Sanskrit Text**")
            st.text(str(row.get("original_text", "")))
else:
    st.info("Search a keyword to find matching passages.")

st.caption("Prototype corpus: 7 grantha entries; Bhavaprakasha source is partial. Content review pending.")
