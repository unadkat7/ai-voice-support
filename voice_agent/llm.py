"""Generate a short customer-support reply from transcribed speech."""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


SYSTEM_PROMPT = """You are a helpful customer support voice agent
for an e-commerce company.

Keep responses short, natural and conversational.
Do not invent company policies or order details.
Ask for clarification when needed."""


def generate_response(transcript: str) -> str:
    """Send the transcript and system prompt to Gemini and return its reply."""
    if not transcript.strip():
        return "I couldn't hear your question. Could you please repeat it?"

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in .env before running the LLM step.")

    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents=transcript,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        )
        reply = (response.text or "").strip()
        if not reply:
            raise RuntimeError("Gemini returned no text response.")
        return reply
    finally:
        client.close()
