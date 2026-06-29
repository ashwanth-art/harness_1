from flask import Flask, render_template, redirect, url_for
import subprocess
import os
from datetime import datetime
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found. Please check your .env file.")

client = Groq(api_key=GROQ_API_KEY)


def analyze_logs_with_groq(log_text):
    prompt = f"""
You are a senior DevOps CI/CD failure analyzer.

Analyze the CI logs carefully. Do not guess.

Rules:
1. Identify actual value and expected value from the test failure.
2. If the function result is logically correct but the test expected value is wrong, say the test case is wrong.
3. Do not blame the application function unless the logs prove the function is incorrect.
4. Give exact file and line number from logs.
5. Keep explanation beginner-friendly.

Return in this format:

# AI CI Failure Report

## Root Cause
## Exact Error
## Actual vs Expected
## Suggested Fix
## Files to Check
## Beginner Explanation

Logs:
{log_text}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": "You are an expert DevOps and CI/CD assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


@app.route("/")
def home():
    result = {
        "status": "Not Run",
        "logs": None,
        "report": None,
        "run_time": None
    }

    if os.path.exists("latest_result.txt"):
        with open("latest_result.txt", "r", encoding="utf-8") as f:
            result["status"] = f.read().strip()

    if os.path.exists("ci_logs.txt"):
        with open("ci_logs.txt", "r", encoding="utf-8") as f:
            result["logs"] = f.read()

    if os.path.exists("ai_failure_report.md"):
        with open("ai_failure_report.md", "r", encoding="utf-8") as f:
            result["report"] = f.read()

    if os.path.exists("last_run_time.txt"):
        with open("last_run_time.txt", "r", encoding="utf-8") as f:
            result["run_time"] = f.read()

    return render_template("index.html", result=result)


@app.route("/run-analysis")
def run_analysis():
    run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    test_process = subprocess.run(
        ["pytest", "-q"],
        capture_output=True,
        text=True
    )

    logs = test_process.stdout + "\n" + test_process.stderr

    with open("ci_logs.txt", "w", encoding="utf-8") as f:
        f.write(logs)

    with open("last_run_time.txt", "w", encoding="utf-8") as f:
        f.write(run_time)

    if test_process.returncode == 0:
        status = "PASSED"

        with open("latest_result.txt", "w", encoding="utf-8") as f:
            f.write(status)

        with open("ai_failure_report.md", "w", encoding="utf-8") as f:
            f.write("# Test Passed\n\nNo failure found. AI analysis is not required.")

    else:
        status = "FAILED"

        with open("latest_result.txt", "w", encoding="utf-8") as f:
            f.write(status)

        ai_report = analyze_logs_with_groq(logs)

        with open("ai_failure_report.md", "w", encoding="utf-8") as f:
            f.write(ai_report)

    return redirect(url_for("home"))


def add(a, b):
    return a + b


if __name__ == "__main__":
    app.run(debug=True)