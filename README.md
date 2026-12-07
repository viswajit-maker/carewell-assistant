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
<img width="1920" height="1080" alt="01_architecture" src="https://github.com/user-attachments/assets/4084a8fb-315f-4ed5-a22f-0e04de0e75e5" />
<img width="1920" height="1080" alt="02_simple_question" src="https://github.com/user-attachments/assets/57e5f18d-c03f-485e-9eca-514975c2a2a2" />
<img width="1920" height="1080" alt="03_knowledge_question_rag" src="https://github.com/user-attachments/assets/b3733bb4-bc97-49da-8769-837fff9fcc77" />
<img width="1920" height="1080" alt="04_booking_action" src="https://github.com/user-attachments/assets/d312bb8a-d4cd-4ae8-80f2-36f3ad160fbe" />
