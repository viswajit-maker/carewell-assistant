# CareWell Clinic Assistant (RAG + CrewAI Agent + MCP)

## Setup
1. python -m venv venv && source venv/bin/activate   (Windows: venv\Scripts\activate)
2. pip install -r requirements.txt
3. Copy `.env.example` to `.env` and add your own provider API key.
4. python generate_kb.py          # creates clinic_knowledge.pdf from clinic_data.json

## Run
- Chat UI:  streamlit run app.py
- REST API: uvicorn api:app --reload      (docs at http://127.0.0.1:8000/docs)
- Quick test: python agent.py

## Notes
- Edit clinic_data.json, rerun generate_kb.py, then DELETE the chroma_db folder so the PDF is re-indexed.
- appointments.xlsx is created automatically on first run.
- `.env`, appointment records, the generated PDF and Chroma index are local runtime data and are excluded from Git.
