import os
import pandas as pd
import streamlit as st
from agent import ask_agent

appointments_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "appointments.xlsx")

st.set_page_config(page_title="CareWell Assistant", page_icon="🩺", layout="wide")
st.title("🩺 CareWell Clinic Assistant")
st.write("Ask about doctors, fees and services, or book/cancel appointments. "
         "Example: *Which doctor treats back pain?* or *Book a dentist for tomorrow morning*")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Ask about doctors or book an appointment...")

if question:
    history = ""
    for msg in st.session_state.messages[-6:]:
        history = history + msg["role"] + ": " + msg["content"] + "\n"

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = ask_agent(question, history)
        st.write(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})

st.sidebar.header("📅 Appointments")
if os.path.exists(appointments_file):
    appts = pd.read_excel(appointments_file, dtype=str).fillna("")
    appts = appts[appts["status"] == "Confirmed"]
    if appts.empty:
        st.sidebar.write("No confirmed appointments yet.")
    else:
        st.sidebar.dataframe(appts[["appointment_id", "patient_name", "doctor", "date", "time"]], hide_index=True)
else:
    st.sidebar.write("No appointments yet.")
