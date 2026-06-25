from pydantic import BaseModel
from datetime import datetime
from typing import Any, Dict, List, Optional

class UserCreate(BaseModel):
    phone_number: str
    name: Optional[str] = None

class TrustScoreResponse(BaseModel):
    assessment_id: int
    score: int
    base_score: int
    score_band: str
    score_band_label: str
    score_breakdown: Optional[Dict[str, Any]] = None
    message: str
    stability_signals: List[str]
    risk_signals: List[str]
    tips: List[str]
    timestamp: datetime


class AssessmentReportResponse(BaseModel):
    assessment_id: int
    phone_number: str
    score: int
    base_score: int
    score_band: str
    score_band_label: str
    message: str
    stability_signals: List[str]
    risk_signals: List[str]
    tips: List[str]
    score_breakdown: Optional[Dict[str, Any]] = None
    raw_data_summary: Optional[Dict[str, Any]] = None
    persona_label: Optional[str] = None
    persona_id: Optional[str] = None
    explanation_source: Optional[str] = None
    created_at: datetime

class ScoreHistorySummary(BaseModel):
    phone_number: str
    total_assessments: int
    latest_score: Optional[int] = None
    previous_score: Optional[int] = None
    delta_since_previous: Optional[int] = None
    highest_score: Optional[int] = None
    lowest_score: Optional[int] = None
    average_score: Optional[float] = None
    trend: str = "insufficient_data"


class ScoreHistoryChartPoint(BaseModel):
    label: str
    score: int
    assessment_id: int
    created_at: datetime


class ScoreHistoryItem(BaseModel):
    assessment_id: int
    score: int
    score_band: Optional[str] = None
    score_band_label: str
    message: Optional[str] = None
    delta: Optional[int] = None
    stability_signals: List[str] = []
    risk_signals: List[str] = []
    tips: List[str] = []
    created_at: datetime


class ScoreHistoryResponse(BaseModel):
    phone_number: str
    summary: ScoreHistorySummary
    chart_data: List[ScoreHistoryChartPoint]
    assessments: List[ScoreHistoryItem]


class ScoreHistory(BaseModel):
    score: int
    created_at: datetime
    stability_signals: List[str]


class PersonaPreviewResponse(BaseModel):
    phone_number: str
    persona_id: str
    persona_label: str
    persona_description: str
    income_model: str
    monthly_salary_reference: int
    summary: Dict[str, Any]
    sample_transactions: List[Dict[str, Any]]
