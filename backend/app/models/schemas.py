from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class FraudNumberCheckRequest(BaseModel):
    phone_number: str = Field(..., min_length=10, max_length=15)


class FraudReportCreate(BaseModel):
    reported_number: str
    city: str = "Ahmedabad"
    state: str = "Gujarat"
    scam_summary: str


class AnalyzeTextRequest(BaseModel):
    caller_number: str
    transcript: str = Field(..., min_length=3)
    language: Literal["gujarati", "hindi", "hinglish", "english"] = "gujarati"
    city: str = "Ahmedabad"
    vision_risk_score: float = Field(default=0.0, ge=0.0, le=100.0)
    fake_police_detected: bool = False
    call_duration_seconds: int = Field(default=0, ge=0)


class AnalyzeTextResponse(BaseModel):
    audio_risk_score: float
    vision_risk_score: float
    combined_risk_score: float
    alert_triggered: bool
    detected_keywords: List[str]
    alert_message: str
    reason: str
    log_id: Optional[str] = None
