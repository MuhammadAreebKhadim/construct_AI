from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Date, Enum as SQLEnum, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class ViolationType(str, enum.Enum):
    MISSING_PPE = "missing_ppe"
    HAZARD_DETECTED = "hazard_detected"
    UNSAFE_CONDITION = "unsafe_condition"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    FALSE_POSITIVE = "false_positive"


class SafetyViolation(Base):
    __tablename__ = "safety_violations"
    
    id = Column(Integer, primary_key=True, index=True)
    media_file_id = Column(Integer, ForeignKey("media_files.id"), nullable=False, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False, index=True)
    violation_type = Column(SQLEnum(ViolationType), nullable=False, index=True)
    severity = Column(SQLEnum(Severity), nullable=False, index=True)
    description = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    detection_data = Column(JSON, nullable=True)
    review_status = Column(SQLEnum(ReviewStatus), nullable=False, default=ReviewStatus.PENDING, index=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    media_file = relationship("MediaFile", back_populates="violations")
    inspection = relationship("Inspection", back_populates="violations")
    reviewer = relationship("User", back_populates="reviewed_violations", foreign_keys=[reviewed_by])
    risk_assessment = relationship("RiskAssessment", back_populates="violation", uselist=False, cascade="all, delete-orphan")
    corrective_actions = relationship("CorrectiveAction", back_populates="violation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<SafetyViolation(id={self.id}, type={self.violation_type}, severity={self.severity})>"


class ActionStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CorrectiveAction(Base):
    __tablename__ = "corrective_actions"
    
    id = Column(Integer, primary_key=True, index=True)
    violation_id = Column(Integer, ForeignKey("safety_violations.id"), nullable=False, index=True)
    action_description = Column(Text, nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    status = Column(SQLEnum(ActionStatus), nullable=False, default=ActionStatus.PENDING, index=True)
    due_date = Column(Date, nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    completion_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    violation = relationship("SafetyViolation", back_populates="corrective_actions")
    assignee = relationship("User", back_populates="assigned_actions", foreign_keys=[assigned_to])
    
    def __repr__(self):
        return f"<CorrectiveAction(id={self.id}, status={self.status})>"
