AYURSUTRA AI

Classical Ayurveda Knowledge Search & Research Assistant

Project: AYURSUTRA AI
Domain: Ayurveda, Artificial Intelligence and Digital Knowledge Systems
Purpose: Educational and research-oriented retrieval of classical Ayurveda references.

1. About the Project

AYURSUTRA AI is a digital knowledge-search prototype designed to organize and retrieve passages from classical Ayurveda texts.

The project aims to make digitized Ayurvedic literature easier to search, explore and use for academic research.

2. Current Dataset

The current V8 master corpus contains 24,993 records across 8 granthas.

Grantha| Records
Ashtanga Hridaya| 5,953
Sushruta Samhita| 5,513
Kashyapa Samhita| 4,037
Bhela Samhita| 2,817
Charaka Samhita| 2,785
Sharangadhara Samhita| 2,408
Madhava Nidana| 1,031
Bhavaprakasha| 449
Total| 24,993

3. Sharangadhara Samhita Integration

The Sharangadhara Samhita text was obtained from the digitized TEI XML available through the Suśruta Project.

- 3 Khandas
- 32 Adhyayas
- 2,408 extracted text units
- Original text retained in IAST transliteration
- Verification status: "source_digitized_pending_review"

These are extracted text units and should not all be interpreted as independently verified verses.

4. Main Features

- Search across multiple classical Ayurveda texts.
- Filter references by Grantha.
- Display available original Sanskrit text.
- Display Hindi and English meanings wherever available.
- Show source and verification information where present.
- Export retrieved search results as CSV.
- Retrieve relevant references for research questions.
- Responsive web interface built with Streamlit.

5. Technology Stack

- Python
- Streamlit
- Pandas
- Requests
- CSV datasets
- TEI XML text processing
- GitHub
- Streamlit Community Cloud

6. Project Methodology

1. Collect digitized classical text sources.
2. Extract and structure textual passages.
3. Standardize metadata such as Grantha, Sthana, Adhyaya and text identifiers where available.
4. Combine the available datasets into a master corpus.
5. Implement keyword-based reference retrieval.
6. Present retrieved references through a Streamlit interface.
7. Preserve translation availability and verification status.

7. Limitations and Future Work

- Some passages require manual textual verification.
- Hindi and English translations are not available for every record.
- Bhavaprakasha currently has partial coverage, containing only three Vargas.
- Sharangadhara records are digitized text units pending review.
- Live AyurParam GGUF inference through a hosted API is not yet confirmed as integrated into the deployed application.
- Future work includes improved transliteration-aware search, verified translations, expanded text coverage and hosted AI inference.

8. Intended Use

This prototype is intended for educational, academic and research purposes. It is not a medical diagnostic or treatment system and must not be used to generate prescriptions or replace professional medical advice.

9. Project Status

Current milestone: Eight-grantha master corpus and Streamlit knowledge-search prototype.

Dataset version: V8
Total records: 24,993
Grantha coverage: 8

---

AYURSUTRA AI — Preserving Classical Ayurveda Knowledge Through Digital Technology.
