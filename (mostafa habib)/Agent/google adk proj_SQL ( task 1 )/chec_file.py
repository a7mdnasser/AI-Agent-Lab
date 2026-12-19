from dotenv import load_dotenv
load_dotenv()

import os
import sys

print("Python:", sys.version.split()[0])
print("Venv  :", "OK" if ".venv" in sys.executable else "not .venv")

try:
    import google.adk
    print("google-adk: OK")
except ImportError:
    print("google-adk: not installed")

print("API Key:", "found" if os.getenv("GOOGLE_API_KEY") else "missing")

from google import genai

MODEL = os.getenv("ADK_MODEL", "gemini-3.1-flash-lite")
client = genai.Client()
r = client.models.generate_content(model=MODEL, contents="welcome")
print("Gemini:", r.text)
