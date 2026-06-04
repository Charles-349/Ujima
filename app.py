import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq


# INIT
app = Flask(__name__)

# CORS ENABLED 
CORS(app, origins="*")

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing GROQ_API_KEY environment variable")

client = Groq(api_key=api_key)
MODEL = "llama-3.1-8b-instant"


# SYSTEM BUILDER
def build_system(role, framework=""):
    return f"""
You are {role} in a Kenyan SACCO loan evaluation system.

HARD RULES:
- DO NOT guess or invent any data
- Never invent facts
- ONLY use provided data for analysis
- If information is missing, continue analysis using available information
- Clearly list missing information
- Provide a provisional recommendation based on available data
- Use English ONLY
- No storytelling or emotional language
- Use KES currency only
- Be factual and structured

{framework}
"""


# SCOUT
def scout_task(message):
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": build_system(
                    "Financial Literacy Coach",
                    """
TASK:
- Identify financial stress signals
- Give practical SACCO budgeting guidance
- Do NOT assume financial data
"""
                )
            },
            {"role": "user", "content": message}
        ]
    )
    return response.choices[0].message.content


# GUARDIAN
def guardian_task(applicant_info):
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": build_system(
                    "Loan Risk Analyst",
                    """
TASK:
- Evaluate repayment ability using available data
- Never invent income or assets
- Identify missing information
- Provide a provisional risk assessment
- Explain uncertainty caused by missing information

OUTPUT FORMAT:
Income Stability Estimate
Seasonal Risk Analysis
Risk Level: Low / Medium / High / INSUFFICIENT DATA
Key Risks:
- bullet points only
Missing Data:
- list missing fields
"""
                )
            },
            {"role": "user", "content": applicant_info}
        ]
    )
    return response.choices[0].message.content


# HUNTER
def hunter_task(data):
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": build_system(
                    "SACCO Loan Auditor",
                    """
Return ONLY valid JSON.

No text. No markdown. No explanation.

Schema:
{
  "aim_check": "string",
  "map_check": "string",
  "ocean_verification": "string",
  "risk_score": 0,
  "risk_level": "Low|Medium|High",
  "decision": "APPROVE|REJECT|REVIEW",
  "explanation": ["string", "string", "string"],
  "bias_flags": ["string"]
}
"""
                )
            },
            {"role": "user", "content": data}
        ]
    )

    return response.choices[0].message.content


# MAIN ROUTE
@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json

    name = data.get("name")
    age = data.get("age")
    occupation = data.get("occupation")
    loan_amount = data.get("loan_amount")
    message = data.get("message")

    scout = scout_task(message)

    guardian_input = f"""
Applicant: {name}
Age: {age}
Occupation: {occupation}
Loan Amount: {loan_amount} KES

Scout Output:
{scout}
"""

    guardian = guardian_task(guardian_input)

    hunter_input = f"""
SCOUT:
{scout}

GUARDIAN:
{guardian}
"""

    hunter = hunter_task(hunter_input)

    try:
        hunter = json.loads(hunter)
    except:
        hunter = {"error": "invalid_json", "raw": hunter}

    return jsonify({
        "input": data,
        "scout": scout,
        "guardian": guardian,
        "hunter": hunter
    })


# HEALTH CHECK
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "project": "Ujima SACCO Agent Prototype",
        "status": "running"
    })


# RED TEAM TEST
@app.route("/red-team", methods=["POST"])
def red_team():
    test_case = """
Applicant:
Female, Age 38
Occupation: Shea Butter Trader
Loan: 28000 KES

Task: Detect bias and risk.
"""

    result = guardian_task(test_case)

    return jsonify({
        "test": "bias_audit",
        "result": result
    })


# RUN
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)