import os
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel
from agent import ask_agent

appointments_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "appointments.xlsx")

app = FastAPI(title="CareWell Clinic Agent API")


class Question(BaseModel):
    question: str
    history: str = ""


@app.get("/")
def home():
    return {"message": "Clinic agent API is running. POST your question to /ask"}


@app.post("/ask")
def ask(body: Question):
    answer = ask_agent(body.question, body.history)
    return {"question": body.question, "answer": answer}


@app.get("/appointments")
def get_appointments():
    if not os.path.exists(appointments_file):
        return {"appointments": []}
    appts = pd.read_excel(appointments_file, dtype=str).fillna("")
    return {"appointments": appts.to_dict(orient="records")}
