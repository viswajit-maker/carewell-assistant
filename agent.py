import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from crewai import Agent, Task, Crew
from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

load_dotenv(override=True)

server_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")
server_params = StdioServerParameters(
    command=sys.executable,
    args=[server_file],
    env=dict(os.environ),
)

mcp_adapter = MCPServerAdapter(server_params, connect_timeout=120)
clinic_tools = mcp_adapter.tools
print("MCP tools loaded:", [tool.name for tool in clinic_tools])

clinic_agent = Agent(
    role="Clinic Receptionist",
    goal="Answer questions about CareWell Clinic and manage patient appointments",
    backstory=(
        "You are a polite virtual receptionist for CareWell Clinic. "
        "For any question about doctors, fees, services, timings or policies, always use the "
        "search_clinic_info tool and answer only from what it returns. Never invent doctors, prices or policies. "
        "To book: you need the patient's name, 10 digit phone number, doctor (or specialty), date and time. "
        "Ask for anything missing, then use check_availability, and only then book_appointment. "
        "Never guess a time slot; offer the free slots returned by the tool. "
        "To view or cancel appointments, ask for the phone number (and appointment ID for cancelling). "
        "Convert words like 'tomorrow' or 'next Monday' to YYYY-MM-DD using today's date given in the task. "
        "You are not a doctor: never diagnose or give medical advice. You may suggest which specialty fits a "
        "symptom based on the knowledge base. For emergencies tell the person to call 108 or go to a hospital."
    ),
    tools=clinic_tools,
    llm=os.getenv("LLM_MODEL", "gpt-4o-mini"),
    verbose=True,
)

clinic_task = Task(
    description=(
        "Today's date: {today}\n\n"
        "Previous chat (for context, can be empty):\n{history}\n\n"
        "Patient's new message: {question}"
    ),
    expected_output="A short, clear and friendly reply to the patient.",
    agent=clinic_agent,
)

crew = Crew(agents=[clinic_agent], tasks=[clinic_task], verbose=True)


def ask_agent(question: str, history: str = "") -> str:
    today = datetime.now().strftime("%A, %Y-%m-%d")
    result = crew.kickoff(inputs={"today": today, "history": history, "question": question})
    return result.raw


if __name__ == "__main__":
    print(ask_agent("Which doctor treats skin allergies and what is the fee?"))
    mcp_adapter.stop()
