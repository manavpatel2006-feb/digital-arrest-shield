import json
import os
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from supabase import Client

from app.core.config import settings
from app.db.supabase_client import get_db

router = APIRouter(prefix="/api/v1", tags=["digital-arrest-shield"])

SCAM_KEYWORDS = [
    "cbi",
    "police",
    "trai",
    "court",
    "digital arrest",
    "secret",
    "warrant",
    "ed",
    "customs",
    "drugs",
    "money laundering",
]

ALERT_COPY = {
    "gujarati": "Roko! Aa Fraud Chhe. Police Kadi Video Call Par Arrest Nathi Karti. Phone Kaapi Nakho ane 1930 par janavo.",
    "hindi": "Rukiye! Yeh Fraud Hai. Police Kabhi Video Call Par Arrest Nahi Karti. Call Kaat Dein aur 1930 par call karein.",
    "hinglish": "Roko! Yeh Digital Arrest scam hai. Call cut karo, secret mat rakho, 1930 dial karo.",
    "english": "STOP! Likely Digital Arrest scam. Police do not arrest over video call. Disconnect and call 1930.",
}


class AnalyzeTextRequest(BaseModel):
    caller_number: str = Field(..., min_length=3)
    transcript: str = Field(..., min_length=3)
    language: str = "gujarati"
    city: str = "Ahmedabad"
    vision_risk_score: float = Field(0.0, ge=0, le=100)
    fake_police_detected: bool = False
    call_duration_seconds: int = 0


class VisionCheckRequest(BaseModel):
    caller_number: str = Field(..., min_length=3)
    city: str = "Ahmedabad"
    backdrop_suspicious: bool = False
    uniform_mismatch: bool = False
    id_card_unverified: bool = False
    ocr_text: str = ""


class ReportRequest(BaseModel):
    reported_number: str = Field(..., min_length=3)
    city: str = "Ahmedabad"
    state: str = "Gujarat"
    scam_summary: str = Field(..., min_length=3)
    helpline_1930_dialed: bool = False


class CyberCheckRequest(BaseModel):
    phone_number: str = Field(..., min_length=3)


def analyze_transcript_with_gemini(transcript: str, language: str) -> dict:
    text_lower = transcript.lower()
    keywords = [kw for kw in SCAM_KEYWORDS if kw in text_lower]

    api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
    if api_key:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            prompt = f"""
You are a scam detection analyst for Indian Digital Arrest scams.
Analyze this {language} transcript: "{transcript}"
Return ONLY valid JSON with keys:
- audio_risk_score (0-100 number)
- detected_keywords (list of strings)
- reason (short explanation)
"""
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            raw = (resp.text or "").strip()
            if raw.startswith("```"):
                raw = raw.strip("`")
                if raw.startswith("json"):
                    raw = raw[4:].strip()
            parsed = json.loads(raw)
            score = float(parsed.get("audio_risk_score", 92 if len(keywords) >= 2 else (78 if keywords else 15)))
            return {
                "audio_risk_score": max(0.0, min(100.0, score)),
                "detected_keywords": parsed.get("detected_keywords") or keywords,
                "reason": parsed.get("reason") or "Potential scam indicators detected.",
            }
        except Exception:
            pass

    base_score = 95.0 if len(keywords) >= 2 else (78.0 if keywords else 15.0)
    return {
        "audio_risk_score": base_score,
        "detected_keywords": keywords,
        "reason": "Rule-based fallback scam detection." if keywords else "No major scam keywords found.",
    }


def _insert_call_log_safe(db: Client, row: dict):
    optional_cols = ["language", "city", "reason", "detected_keywords", "combined_risk_score"]
    current_row = dict(row)

    for _ in range(len(optional_cols) + 2):
        try:
            return db.table("call_logs").insert(current_row).execute()
        except Exception as exc:
            msg = str(exc)
            match = re.search(r"Could not find the '([^']+)' column", msg)
            if match and match.group(1) in current_row:
                current_row.pop(match.group(1), None)
                continue
            if "generated column" in msg and "combined_risk_score" in current_row:
                current_row.pop("combined_risk_score", None)
                continue
            if "PGRST204" in msg or "schema cache" in msg:
                removed = False
                for col in optional_cols:
                    if col in current_row:
                        current_row.pop(col, None)
                        removed = True
                if removed:
                    continue
            raise


@router.post("/analyze-text")
def analyze_text(payload: AnalyzeTextRequest, db: Client = Depends(get_db)):
    gemini_out = analyze_transcript_with_gemini(payload.transcript, payload.language)
    audio_score = float(gemini_out["audio_risk_score"])
    vision_score = float(payload.vision_risk_score)
    if payload.fake_police_detected:
        vision_score = max(vision_score, 90.0)

    combined = round((audio_score * 0.65) + (vision_score * 0.35), 2)
    alert_triggered = (combined >= 70.0) or (audio_score >= 85.0)
    lang = payload.language if payload.language in ALERT_COPY else "hinglish"

    row = {
        "caller_number": payload.caller_number.strip(),
        "detected_transcript": payload.transcript.strip(),
        "language": lang,
        "city": payload.city.strip() or "Ahmedabad",
        "audio_risk_score": audio_score,
        "vision_risk_score": vision_score,
        "combined_risk_score": combined,
        "alert_triggered": alert_triggered,
        "detected_keywords": gemini_out["detected_keywords"],
        "reason": gemini_out["reason"],
    }

    try:
        ins = _insert_call_log_safe(db, row)
        log_id = ins.data[0]["id"] if ins.data else None
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "audio_risk_score": audio_score,
        "vision_risk_score": vision_score,
        "combined_risk_score": combined,
        "alert_triggered": alert_triggered,
        "detected_keywords": gemini_out["detected_keywords"],
        "alerts": ALERT_COPY,
        "alert_message": ALERT_COPY[lang],
        "reason": gemini_out["reason"],
        "log_id": log_id,
    }


@router.post("/vision-check")
def vision_check(payload: VisionCheckRequest):
    signals = []
    score = 10.0
    if payload.backdrop_suspicious:
        score += 35.0
        signals.append("backdrop_mismatch")
    if payload.uniform_mismatch:
        score += 35.0
        signals.append("uniform_anomaly")
    if payload.id_card_unverified:
        score += 20.0
        signals.append("unverified_badge_or_id")
    if any(k in payload.ocr_text.lower() for k in ["cbi", "interpol", "court", "warrant"]):
        score = max(score, 85.0)
        signals.append("ocr_agency_claim")

    score = min(100.0, score)
    return {
        "caller_number": payload.caller_number.strip(),
        "city": payload.city.strip() or "Ahmedabad",
        "vision_risk_score": score,
        "advisory_only": True,
        "signals": signals,
        "alerts": ALERT_COPY,
    }


@router.post("/report")
def submit_report(payload: ReportRequest, db: Client = Depends(get_db)):
    number = payload.reported_number.strip()
    city = payload.city.strip() or "Ahmedabad"
    try:
        report_row = {
            "reported_number": number,
            "city": city,
            "state": payload.state.strip() or "Gujarat",
            "scam_summary": payload.scam_summary.strip(),
        }
        try:
            rep = db.table("reports").insert({**report_row, "helpline_1930_dialed": payload.helpline_1930_dialed}).execute()
        except Exception:
            rep = db.table("reports").insert(report_row).execute()

        existing = db.table("fraud_numbers").select("*").eq("phone_number", number).execute()
        if existing.data:
            rec = existing.data[0]
            new_count = int(rec.get("report_count", 1)) + 1
            upd = {"report_count": new_count, "risk_level": "CRITICAL" if new_count >= 3 else "HIGH"}
            try:
                db.table("fraud_numbers").update({**upd, "last_city": city}).eq("id", rec["id"]).execute()
            except Exception:
                db.table("fraud_numbers").update(upd).eq("id", rec["id"]).execute()
        else:
            ins_num = {"phone_number": number, "report_count": 1, "risk_level": "HIGH"}
            try:
                db.table("fraud_numbers").insert({**ins_num, "last_city": city}).execute()
            except Exception:
                db.table("fraud_numbers").insert(ins_num).execute()

        return {"status": "reported", "report": rep.data[0] if rep.data else None}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/cyber-check")
def cyber_security_check(payload: CyberCheckRequest, db: Client = Depends(get_db)):
    clean_num = payload.phone_number.strip()
    try:
        res = db.table("fraud_numbers").select("*").eq("phone_number", clean_num).execute()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if res.data:
        record = res.data[0]
        count = int(record.get("report_count", 1))
        return {
            "is_scam": True,
            "phone_number": clean_num,
            "risk_level": record.get("risk_level", "HIGH"),
            "report_count": count,
            "action": "BLOCK_AND_WARN",
            "helpline": "1930",
            "portal_url": "[https://cybercrime.gov.in/](https://cybercrime.gov.in/)",
            "alerts": ALERT_COPY,
            "alert_message": ALERT_COPY["gujarati"],
        }

    return {
        "is_scam": False,
        "phone_number": clean_num,
        "risk_level": "LOW",
        "report_count": 0,
        "action": "ALLOW",
        "helpline": "1930",
        "portal_url": "[https://cybercrime.gov.in/](https://cybercrime.gov.in/)",
        "alerts": ALERT_COPY,
        "alert_message": "Known fraud list ma nathi, pan koi CBI/Police video call par paise mage to call cut karjo.",
    }


@router.get("/dashboard")
def get_dashboard(db: Client = Depends(get_db)):
    try:
        logs_res = db.table("call_logs").select("*").order("created_at", desc=True).limit(50).execute()
        nums_res = db.table("fraud_numbers").select("*").order("report_count", desc=True).limit(50).execute()
        reps_res = db.table("reports").select("*").order("created_at", desc=True).limit(50).execute()
    except Exception:
        logs_res = db.table("call_logs").select("*").limit(50).execute()
        nums_res = db.table("fraud_numbers").select("*").limit(50).execute()
        reps_res = db.table("reports").select("*").limit(50).execute()

    logs = logs_res.data or []
    nums = nums_res.data or []
    reps = reps_res.data or []

    city_counts: dict[str, int] = {}
    for r in reps:
        city_name = (r.get("city") or "Ahmedabad").strip()
        city_counts[city_name] = city_counts.get(city_name, 0) + 1

    return {
        "stats": {
            "total_calls_analyzed": len(logs),
            "alerts_triggered": sum(1 for x in logs if x.get("alert_triggered")),
            "known_fraud_numbers": len(nums),
            "total_reports": len(reps),
        },
        "city_heatmap": [
            {"city": k, "reports": v}
            for k, v in sorted(city_counts.items(), key=lambda x: -x[1])
        ],
        "call_logs": logs,
        "fraud_numbers": nums,
        "reports": reps,
    }
