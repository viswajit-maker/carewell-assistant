"""Builds clinic_knowledge.pdf from clinic_data.json (run once: python generate_kb.py).
Every entry starts with the word 'Entry:' so rag.py can split the PDF into clean chunks."""
import os
import json
from fpdf import FPDF

folder = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(folder, "clinic_data.json"), encoding="utf-8"))

pdf = FPDF()
pdf.add_page()
pdf.set_auto_page_break(auto=True, margin=15)


def write(text, size=11, bold=False):
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.multi_cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")


write(data["clinic_name"] + " Knowledge Base", 16, True)
write(data["intro"])
write("")

for d in data["doctors"]:
    write("Entry: Doctor")
    write("Doctor Name: " + d["name"])
    write("Doctor ID: " + d["id"])
    write("Specialty: " + d["specialty"])
    write("Consultation Fee: Rs. " + str(d["fee"]))
    write("Available Days: " + ", ".join(d["days"]))
    write("Time Slots: " + ", ".join(d["slots"]) + " (each slot is 30 minutes)")
    write("Treats: " + d["details"])
    write("")

for s in data["services"]:
    write("Entry: Service")
    write("Service Name: " + s["name"])
    write("Price: Rs. " + str(s["price"]))
    write("Details: " + s["details"])
    write("")

for p in data["policies"]:
    write("Entry: Policy")
    write("Policy: " + p["title"])
    write("Details: " + p["text"])
    write("")

out = os.path.join(folder, "clinic_knowledge.pdf")
pdf.output(out)
print("Created", out)
