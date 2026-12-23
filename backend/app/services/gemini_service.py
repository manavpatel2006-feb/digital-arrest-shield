import json
from google import genai
from google.genai import types
from app.core.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

ALERTS = {
    "gujarati": "SAVDHAN! Aa Digital Arrest Scam chhe. Call cut karo, police video call par arrest nathi karti.",
    "hindi": "SAVDHAN! Yeh Digital Arrest Scam hai. Call kaat dein, 1930 par turant call karein.",
    "hinglish": "SAVDHAN! Ye Digital Arrest scam hai. Secret mat rakho, call disconnect karo.",
    "english": "WARNING! Digital Arrest scam detected. Hang up and report to 1930.",
}


def analyze_scam_script(transcript: str, language: str = "gujarati") -> dict:
    prompt = f"""
Analyze this call transcript for India's Digital Arrest scam indicators
(CBI/Police/ED/Customs threats, secrecy, video call arrest, money pressure):
"{transcript}"

Return JSON only:
{{"audio_risk_score": 0-100, "detected_keywords": ["..."], "reason": "short line"}}
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )
    try:
        data = json.loads(resp.text)
    except Exception:
        data = {"audio_risk_score": 0.0, "detected_keywords": [], "reason": "Parse fallback"}

    score = max(0.0, min(100.0, float(data.get("audio_risk_score", 0.0))))
    return {
        "audio_risk_score": score,
        "detected_keywords": data.get("detected_keywords") or [],
        "reason": data.get("reason", ""),
        "alert_message": ALERTS.get(language, ALERTS["gujarati"]),
    }
