from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    consent_given = Column(String, default="no")  # yes/no
    created_at = Column(DateTime, default=func.now())

class TrustScore(Base):
    __tablename__ = "trust_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    phone_number = Column(String, nullable=False)
    score = Column(Integer, nullable=False)  # 300-900
    stability_signals = Column(JSON, nullable=True)
    risk_signals = Column(JSON, nullable=True)
    tips = Column(JSON, nullable=True)
    raw_data_summary = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now())
