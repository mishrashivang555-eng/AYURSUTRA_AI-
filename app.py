
import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="AYURSUTRA AI", page_icon="🌿", layout="wide")
st.title("🌿 AYURSUTRA AI")
st.caption("Ayurvedic Grantha Search Prototype")

data_path = Path(__file__).parent / "ayusutra_search_corpus_v2.csv"
df = pd.read_csv(data_path)

granthas = ["All"] + sorted(df["grantha"].dropna().unique().tolist())
selected_grantha = st.selectbox("Select Grantha", granthas)
query = st.text_input("Search Sanskrit / Hindi / English keyword", placeholder="उदाहरण: अथ, वात, पित्त")

mask = df["original_text"].fillna("").str.contains(query, case=False, regex=False)
mask = mask & ((df["grantha"] == selected_grantha) | (selected_grantha == "All"))
results = df.loc[mask, ["grantha", "sthana", "adhyaya_number", "chapter_xml_id", "source_xml_id", "original_text"]]

st.write("Total matching passages:", len(results))
st.dataframe(results, use_container_width=True, hide_index=True)
st.caption("Prototype data: 7 granthas; Bhavaprakasha source is partial.")
