from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from dotenv import load_dotenv
from groq import Groq
import os
import json

# Load environment variables
load_dotenv()

# API key from .env
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

print("Groq API Loaded:", GROQ_API_KEY[:10] if GROQ_API_KEY else "Not Found")

# Groq client
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

app = FastAPI()

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SymptomInput(BaseModel):
    age: int
    gender: str
    symptoms: List[str]
    duration: str
    medical_history: str


class ReportInput(BaseModel):
    age: int
    gender: str
    symptoms: List[str]
    duration: str
    medical_history: str
    possible_conditions: List[str]
    urgency: str
    next_steps: List[str]
    red_flags: List[str]
    disclaimer: str


HIGH_RISK = [
    "chest pain",
    "difficulty breathing",
    "shortness of breath",
    "fainting",
    "seizure",
    "severe bleeding",
    "unconscious",
    "one-sided weakness"
]


@app.get("/")
def home():
    return {"message": "MediScan AI Backend Running"}


def emergency_check(symptoms: List[str]):
    symptoms_lower = [s.lower().strip() for s in symptoms]

    for symptom in symptoms_lower:
        if symptom in HIGH_RISK:
            return {
                "possible_conditions": ["Serious medical condition possible"],
                "urgency": "High",
                "next_steps": [
                    "Seek emergency care immediately",
                    "Contact emergency services"
                ],
                "red_flags": ["Emergency symptoms detected"],
                "disclaimer": "This is not a medical diagnosis. Seek urgent medical help immediately."
            }

    return None
def rule_based_triage(data: SymptomInput):
    symptoms = [s.lower().strip() for s in data.symptoms]

    if "fever" in symptoms and "cough" in symptoms:
        return {
            "possible_conditions": ["Flu", "Viral Infection", "Common Cold"],
            "urgency": "Medium",
            "next_steps": [
                "Rest",
                "Drink fluids",
                "Monitor symptoms"
            ],
            "red_flags": [
                "High fever",
                "Breathing difficulty"
            ],
            "disclaimer": "This is not medical advice."
        }

    if "headache" in symptoms:
        return {
            "possible_conditions": ["Migraine", "Stress", "Dehydration"],
            "urgency": "Low",
            "next_steps": [
                "Rest",
                "Drink water",
                "Reduce screen time"
            ],
            "red_flags": [
                "Vision problems",
                "Severe pain"
            ],
            "disclaimer": "This is not medical advice."
        }

    if "fever" in symptoms and "sore throat" in symptoms:
        return {
            "possible_conditions": [
                "Flu",
                "Throat infection",
                "Viral infection"
            ],
            "urgency": "Medium",
            "next_steps": [
                "Rest",
                "Drink warm fluids",
                "Monitor fever"
            ],
            "red_flags": [
                "High fever",
                "Difficulty swallowing"
            ],
            "disclaimer": "This is not medical advice."
        }

    if "stomach pain" in symptoms:
        return {
            "possible_conditions": [
                "Food poisoning",
                "Indigestion",
                "Gastritis"
            ],
            "urgency": "Medium",
            "next_steps": [
                "Drink fluids",
                "Avoid heavy food",
                "Rest"
            ],
            "red_flags": [
                "Severe pain",
                "Persistent vomiting"
            ],
            "disclaimer": "This is not medical advice."
        }

    if "dizziness" in symptoms:
        return {
            "possible_conditions": [
                "Low blood pressure",
                "Dehydration",
                "Fatigue"
            ],
            "urgency": "Low",
            "next_steps": [
                "Sit down and rest",
                "Drink water",
                "Avoid sudden movements"
            ],
            "red_flags": [
                "Fainting",
                "Chest pain"
            ],
            "disclaimer": "This is not medical advice."
        }

    if "vomiting" in symptoms:
        return {
            "possible_conditions": [
                "Food poisoning",
                "Stomach infection",
                "Gastroenteritis"
            ],
            "urgency": "Medium",
            "next_steps": [
                "Drink fluids",
                "Rest",
                "Avoid solid food temporarily"
            ],
            "red_flags": [
                "Blood in vomit",
                "Severe dehydration"
            ],
            "disclaimer": "This is not medical advice."
        }

    return {
        "possible_conditions": ["General illness"],
        "urgency": "Low",
        "next_steps": [
            "Rest",
            "Monitor symptoms"
        ],
        "red_flags": [],
        "disclaimer": "This is not medical advice."
    }


def extract_json_from_text(text: str):
    text = text.strip()

    # Direct JSON
    try:
        return json.loads(text)
    except:
        pass

    # JSON inside markdown block
    if "```json" in text:
        try:
            start = text.index("```json") + 7
            end = text.index("```", start)
            json_text = text[start:end].strip()
            return json.loads(json_text)
        except:
            pass

    if "```" in text:
        try:
            start = text.index("```") + 3
            end = text.index("```", start)
            json_text = text[start:end].strip()
            return json.loads(json_text)
        except:
            pass

    # First {...} block
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        json_text = text[start:end]
        return json.loads(json_text)
    except:
        pass

    raise ValueError("No valid JSON found in AI response")


def ai_triage(data: SymptomInput):
    if client is None:
        print("Groq client not found, using fallback")
        return rule_based_triage(data)

    prompt = f"""
You are a cautious health triage assistant.

Patient Details:
Age: {data.age}
Gender: {data.gender}
Symptoms: {", ".join(data.symptoms)}
Duration: {data.duration}
Medical History: {data.medical_history}

Return ONLY valid JSON in exactly this structure:

{{
  "possible_conditions": ["condition1", "condition2", "condition3"],
  "urgency": "Low",
  "next_steps": ["step1", "step2", "step3"],
  "red_flags": ["flag1", "flag2"],
  "disclaimer": "This is not a medical diagnosis."
}}

Rules:
- Do not provide a definitive diagnosis
- Be cautious
- Use only one of: Low, Medium, High
- Keep results short and safe
- If symptoms may be serious, use High
"""

    try:
        print("Using Groq AI for triage...")

        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_completion_tokens=1024,
            top_p=1
        )

        content = completion.choices[0].message.content
        print("AI RAW RESPONSE:", content)

        parsed = extract_json_from_text(content)

        return {
            "possible_conditions": parsed.get("possible_conditions", ["General illness"]),
            "urgency": parsed.get("urgency", "Low"),
            "next_steps": parsed.get("next_steps", ["Monitor symptoms"]),
            "red_flags": parsed.get("red_flags", []),
            "disclaimer": parsed.get("disclaimer", "This is not a medical diagnosis.")
        }

    except Exception as e:
        print("Groq AI error:", e)
        return rule_based_triage(data)


@app.post("/analyze-symptoms")
def analyze_symptoms(data: SymptomInput):
    emergency_result = emergency_check(data.symptoms)
    if emergency_result:
        return emergency_result

    return ai_triage(data)


@app.post("/generate-report")
def generate_report(data: ReportInput):
    os.makedirs("reports", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{timestamp}.txt"
    filepath = os.path.join("reports", filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("MediScan AI Health Report\n")
        f.write("==========================\n\n")
        f.write(f"Generated At: {datetime.now()}\n\n")

        f.write("Patient Details\n")
        f.write("----------------\n")
        f.write(f"Age: {data.age}\n")
        f.write(f"Gender: {data.gender}\n")
        f.write(f"Symptoms: {', '.join(data.symptoms)}\n")
        f.write(f"Duration: {data.duration}\n")
        f.write(f"Medical History: {data.medical_history}\n\n")

        f.write("Analysis Result\n")
        f.write("----------------\n")
        f.write(f"Possible Conditions: {', '.join(data.possible_conditions)}\n")
        f.write(f"Urgency: {data.urgency}\n")
        f.write(f"Next Steps: {', '.join(data.next_steps)}\n")
        f.write(f"Red Flags: {', '.join(data.red_flags)}\n\n")

        f.write("Disclaimer\n")
        f.write("-----------\n")
        f.write(data.disclaimer + "\n")

    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="text/plain"
    )


@app.post("/generate-report-pdf")
def generate_report_pdf(data: ReportInput):
    os.makedirs("reports", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{timestamp}.pdf"
    filepath = os.path.join("reports", filename)

    c = canvas.Canvas(filepath, pagesize=letter)
    y = 750

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "MediScan AI Health Report")
    y -= 30

    c.setFont("Helvetica", 11)
    lines = [
        f"Generated At: {datetime.now()}",
        "",
        "Patient Details",
        f"Age: {data.age}",
        f"Gender: {data.gender}",
        f"Symptoms: {', '.join(data.symptoms)}",
        f"Duration: {data.duration}",
        f"Medical History: {data.medical_history}",
        "",
        "Analysis Result",
        f"Possible Conditions: {', '.join(data.possible_conditions)}",
        f"Urgency: {data.urgency}",
        f"Next Steps: {', '.join(data.next_steps)}",
        f"Red Flags: {', '.join(data.red_flags)}",
        "",
        "Disclaimer",
        data.disclaimer
    ]

    for line in lines:
        c.drawString(50, y, line)
        y -= 20
        if y < 50:
            c.showPage()
            y = 750

    c.save()

    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/pdf"
    )


@app.get("/test-ai")
def test_ai():
    if client is None:
        return {"message": "Groq client not initialized"}

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "user",
                    "content": "Reply with exactly: Groq AI is working"
                }
            ],
            temperature=0
        )

        return {
            "response": completion.choices[0].message.content
        }

    except Exception as e:
        return {"error": str(e)}