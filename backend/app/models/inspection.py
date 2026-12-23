from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Enum as SQLEnum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class InspectionStatus(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Inspection(Base):
    __tablename__ = "inspections"
    
    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("construction_sites.id"), nullable=False, index=True)
    inspector_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    inspection_date = Column(Date, nullable=False, index=True)
    status = Column(SQLEnum(InspectionStatus), nullable=False, default=InspectionStatus.DRAFT, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    site = relationship("ConstructionSite", back_populates="inspections")
    inspector = relationship("User", back_populates="inspections", foreign_keys=[inspector_id])
    media_files = relationship("MediaFile", back_populates="inspection", cascade="all, delete-orphan")
    violations = relationship("SafetyViolation", back_populates="inspection")
    reports = relationship("Report", back_populates="inspection")
    
    def __repr__(self):
        return f"<Inspection(id={self.id}, site_id={self.site_id}, status={self.status})>"
