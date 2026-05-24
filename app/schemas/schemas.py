from pydantic import BaseModel
from datetime import datetime
from typing import List, Dict, Optional

class UserCreate(BaseModel):
    phone_number: str
    name: Optional[str] = None

class TrustScoreResponse(BaseModel):
    score: int
    message: str
    stability_signals: List[str]
    risk_signals: List[str]
    tips: List[str]
    timestamp: datetime

class ScoreHistory(BaseModel):
    score: int
    created_at: datetime
    stability_signals: List[str]
