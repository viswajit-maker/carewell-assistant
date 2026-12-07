import os
import json
from datetime import datetime
import pandas as pd
from mcp.server.fastmcp import FastMCP
import rag

folder = os.path.dirname(os.path.abspath(__file__))
appointments_file = os.path.join(folder, "appointments.xlsx")
data_file = os.path.join(folder, "clinic_data.json")

COLUMNS = ["appointment_id", "patient_name", "phone", "doctor", "specialty", "date", "time", "status"]

if not os.path.exists(appointments_file):
    pd.DataFrame(columns=COLUMNS).to_excel(appointments_file, index=False)

mcp = FastMCP("clinic-assistant")


# ---------- helpers ----------
def load_doctors():
    with open(data_file, encoding="utf-8") as f:
        return json.load(f)["doctors"]


def load_appointments():
    return pd.read_excel(appointments_file, dtype=str).fillna("")


def save_appointments(df):
    df.to_excel(appointments_file, index=False)


def find_doctor(text):
    """Match by doctor name, id or specialty (e.g. 'dentist', 'Dr. Anita')."""
    text = text.strip().lower()
    for d in load_doctors():
        if text in d["name"].lower() or text == d["id"].lower() or text in d["specialty"].lower():
            return d
    return None


def parse_date(date_text):
    try:
        return datetime.strptime(date_text.strip(), "%Y-%m-%d")
    except ValueError:
        return None


def free_slots(doctor, date_text):
    day = parse_date(date_text)
    appts = load_appointments()
    taken = appts[
        (appts["doctor"] == doctor["name"]) & (appts["date"] == date_text) & (appts["status"] == "Confirmed")
    ]["time"].tolist()
    return [s for s in doctor["slots"] if s not in taken]


def check_day(doctor, date_text):
    """Returns an error message if the date is invalid, else None."""
    day = parse_date(date_text)
    if day is None:
        return "Invalid date. Please use the format YYYY-MM-DD."
    if day.date() < datetime.now().date():
        return "That date is in the past. Please choose a future date."
    if day.strftime("%a") not in doctor["days"]:
        return doctor["name"] + " is not available on " + day.strftime("%A") + ". Available days: " + ", ".join(doctor["days"]) + "."
    return None


# ---------- tools ----------
@mcp.tool()
def search_clinic_info(question: str) -> str:
    """Search the clinic knowledge base PDF. Use this for any question about doctors,
    specialties, fees, services, test prices, timings, cancellation or payment policies."""
    return rag.search(question)


@mcp.tool()
def check_availability(doctor: str, date: str) -> str:
    """List the free time slots of a doctor on a date. 'doctor' can be the doctor's name
    or specialty (e.g. 'Dentist'). 'date' must be in YYYY-MM-DD format."""
    d = find_doctor(doctor)
    if d is None:
        return "No doctor found for '" + doctor + "'."
    error = check_day(d, date)
    if error:
        return error
    slots = free_slots(d, date)
    if not slots:
        return d["name"] + " is fully booked on " + date + "."
    return d["name"] + " (" + d["specialty"] + ") is free on " + date + " at: " + ", ".join(slots)


@mcp.tool()
def book_appointment(patient_name: str, phone: str, doctor: str, date: str, time: str) -> str:
    """Book an appointment. Needs patient name, 10 digit phone number, doctor name or specialty,
    date (YYYY-MM-DD) and time (HH:MM, 24 hour). Check availability first."""
    d = find_doctor(doctor)
    if d is None:
        return "No doctor found for '" + doctor + "'."
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) != 10:
        return "Please give a valid 10 digit phone number."
    error = check_day(d, date)
    if error:
        return error
    if time not in free_slots(d, date):
        return "The " + time + " slot is not available. Free slots: " + (", ".join(free_slots(d, date)) or "none")

    appts = load_appointments()
    numbers = [int(a[1:]) for a in appts["appointment_id"] if a[1:].isdigit()]
    new_id = "A" + str((max(numbers) if numbers else 100) + 1)

    new_row = pd.DataFrame([{
        "appointment_id": new_id, "patient_name": patient_name.strip(), "phone": digits,
        "doctor": d["name"], "specialty": d["specialty"], "date": date, "time": time, "status": "Confirmed",
    }])
    save_appointments(pd.concat([appts, new_row], ignore_index=True))
    return ("Booked! ID " + new_id + ": " + patient_name + " with " + d["name"] + " (" + d["specialty"] +
            ") on " + date + " at " + time + ". Fee: Rs. " + str(d["fee"]) + " payable at the clinic.")


@mcp.tool()
def view_appointments(phone: str) -> str:
    """Show all confirmed appointments for a patient using their 10 digit phone number."""
    digits = "".join(c for c in phone if c.isdigit())
    appts = load_appointments()
    mine = appts[(appts["phone"] == digits) & (appts["status"] == "Confirmed")]
    if mine.empty:
        return "No confirmed appointments found for this phone number."
    return mine[["appointment_id", "patient_name", "doctor", "date", "time"]].to_string(index=False)


@mcp.tool()
def cancel_appointment(appointment_id: str, phone: str) -> str:
    """Cancel an appointment. Needs the appointment ID and the phone number used to book it."""
    digits = "".join(c for c in phone if c.isdigit())
    appts = load_appointments()
    match = (appts["appointment_id"].str.upper() == appointment_id.strip().upper()) & (appts["status"] == "Confirmed")
    if not match.any():
        return "No confirmed appointment found with ID " + appointment_id + "."
    if appts.loc[match, "phone"].iloc[0] != digits:
        return "The phone number does not match this appointment."
    appts.loc[match, "status"] = "Cancelled"
    save_appointments(appts)
    return "Appointment " + appointment_id + " has been cancelled."


if __name__ == "__main__":
    mcp.run(transport="stdio")
