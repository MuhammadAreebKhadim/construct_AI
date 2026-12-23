from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    violation_id = Column(Integer, ForeignKey("safety_violations.id"), nullable=False, unique=True, index=True)
    risk_category = Column(String(100), nullable=False, index=True)
    severity_score = Column(Integer, nullable=False)  # 1-10
    likelihood_score = Column(Integer, nullable=False)  # 1-10
    risk_level = Column(SQLEnum(RiskLevel), nullable=False, index=True)
    explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    violation = relationship("SafetyViolation", back_populates="risk_assessment")
    
    def __repr__(self):
        return f"<RiskAssessment(id={self.id}, risk_level={self.risk_level})>"
