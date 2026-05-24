from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.mock_data import generate_mock_transactions
from app.services.llm_scoring import generate_trust_score
from app.models.models import TrustScore, User
from app.schemas.schemas import TrustScoreResponse
from datetime import datetime

router = APIRouter(prefix="/api", tags=["trust-score"])

@router.get("/generate-score")   # Changed to GET for easy testing
async def generate_score(phone_number: str, db: Session = Depends(get_db)):
    """Main endpoint to generate Trust Score"""
    
    # Check or create user
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        user = User(phone_number=phone_number, consent_given="yes")
        db.add(user)
        db.commit()
        db.refresh(user)
    
    # Generate mock data
    mock_data = generate_mock_transactions(phone_number)
    
    # Get score from LLM
    score_result = generate_trust_score(mock_data)
    
    # Save to database
    trust_score = TrustScore(
        user_id=user.id,
        phone_number=phone_number,
        score=score_result["score"],
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        raw_data_summary=mock_data["summary"]
    )
    db.add(trust_score)
    db.commit()
    db.refresh(trust_score)
    
    return TrustScoreResponse(
        score=score_result["score"],
        message=f"Your Trust Score is {score_result['score']}/900",
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        timestamp=datetime.now()
    )

@router.get("/history/{phone_number}")
async def get_score_history(phone_number: str, db: Session = Depends(get_db)):
    """Get previous scores"""
    scores = db.query(TrustScore).filter(TrustScore.phone_number == phone_number)\
                .order_by(TrustScore.created_at.desc()).limit(5).all()
    return scores
