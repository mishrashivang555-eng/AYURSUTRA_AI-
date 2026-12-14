🌿 AYURSUTRA AI

Classical Ayurveda Knowledge Search & Research Assistant

Project Domain: Ayurveda, Artificial Intelligence and Digital Knowledge Systems
Purpose: Educational and research-oriented retrieval of classical Ayurveda references.

1. About the Project

AYURSUTRA AI is a digital knowledge-search prototype designed to organize and retrieve passages from classical Ayurveda texts.

It aims to make digitized Ayurvedic literature easier to search, explore and use for academic research.

2. Current Dataset – V9

The current V9 search corpus contains 25,242 records across 8 classical Ayurveda granthas.

Grantha| Records
Ashtanga Hridaya| 5,953
Sushruta Samhita| 5,513
Kashyapa Samhita| 4,037
Bhela Samhita| 2,817
Charaka Samhita| 2,785
Sharangadhara Samhita| 2,408
Madhava Nidana| 1,031
Bhavaprakasha| 449
V8 Baseline Total| 24,993

V9 update: 249 additional Grahani-related records have been added to the V8 baseline.

V9 Total: 25,242 records.

3. Main Features

- Search across eight classical Ayurveda granthas.
- Filter search results by Grantha.
- Retrieve relevant passages using keyword-based search.
- Curated Agni–Grahani topic mapping.
- Display available original Sanskrit text.
- Display Hindi and English meanings wherever available.
- Show source and verification information wherever available.
- Export search results as CSV.
- V9 corpus loading with V8 fallback.
- Responsive Streamlit-based interface.

4. Search and Retrieval Method

The prototype currently uses:

- Keyword-based retrieval.
- Curated Agni–Grahani query mapping.
- General keyword-overlap retrieval.
- Dataset-based reference retrieval.

The current general retrieval system is not an embedding-based semantic RAG system. Retrieved passages should be checked against their original textual sources.

5. Technology Stack

- Python
- Streamlit
- Pandas
- CSV datasets
- TEI XML text processing
- GitHub
- Streamlit Community Cloud

6. Dataset and Verification

The project combines digitized classical text sources and structured research datasets.

Not every extracted passage has undergone independent scholarly verification. Original text, translations, source references and verification status are displayed wherever available.

7. Limitations and Responsible Use

- This is an educational and research prototype.
- Search results are references for further study, not medical diagnoses.
- Not all passages or translations are independently verified.
- AyurParam API integration is not claimed as a feature of the current deployed application.
- The prototype does not replace qualified Ayurvedic clinical judgment or original grantha consultation.

8. Future Scope

- Improved semantic search and RAG.
- Additional classical Ayurveda granthas.
- Better source-level verification.
- Expanded Hindi and English translation coverage.
- AyurParam integration and evaluation.
- Advanced research-oriented retrieval features.

9. Project Status

Current Version: V9
Dataset Size: 25,242 records
Grantha Coverage: 8
Application: Streamlit

---

AYURSUTRA AI – Connecting Classical Ayurveda Knowledge with Digital Research.
