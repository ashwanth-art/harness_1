import os
from groq import Groq
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Read Groq API key
api_key = os.getenv("GROQ_API_KEY")

# Check if key exists
if not api_key:
    raise ValueError("GROQ_API_KEY not found. Please check your .env file.")

client = Groq(api_key=api_key)


def analyze_logs(log_text):
    prompt = f"""
You are a senior DevOps CI/CD failure analyzer.

Analyze the CI logs carefully. Do not guess.

Important rules:
1. Identify the actual value and expected value from the test failure.
2. If the function result is logically correct but the test expected value is wrong, clearly say the test case is wrong.
3. Do not blame the application function unless the logs prove the function is incorrect.
4. Give the exact file and line number from the logs.
5. Keep the explanation simple for a beginner.

Return the answer in this format:

# AI CI Failure Report

## Root Cause
Explain the real reason for the failure.

## Exact Error
Mention the exact failed assertion.

## Actual vs Expected
Show actual value and expected value.

## Suggested Fix
Give the corrected code.

## Files to Check
Mention the exact file and function.

## Beginner Explanation
Explain in simple words.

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


if __name__ == "__main__":
    log_file = "ci_logs.txt"

    if not os.path.exists(log_file):
        print("ci_logs.txt not found. First run pytest and save logs.")
        exit(1)

    with open(log_file, "r", encoding="utf-8") as f:
        logs = f.read()

    report = analyze_logs(logs)

    with open("ai_failure_report.md", "w", encoding="utf-8") as f:
        f.write(report)

    print(report)