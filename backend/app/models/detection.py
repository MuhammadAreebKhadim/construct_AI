from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum, ForeignKey, Boolean, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class DetectionType(str, enum.Enum):
    WORKER = "worker"
    PPE = "ppe"
    HAZARD = "hazard"
    EQUIPMENT = "equipment"


class Detection(Base):
    __tablename__ = "detections"
    
    id = Column(Integer, primary_key=True, index=True)
    media_file_id = Column(Integer, ForeignKey("media_files.id"), nullable=False, index=True)
    class_name = Column(String(100), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)
    detection_type = Column(SQLEnum(DetectionType), nullable=False, index=True)
    metadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    media_file = relationship("MediaFile", back_populates="detections")
    ppe_compliance_as_worker = relationship("PPEComplianceResult", back_populates="worker_detection", foreign_keys="PPEComplianceResult.worker_detection_id")
    
    def __repr__(self):
        return f"<Detection(id={self.id}, class={self.class_name}, confidence={self.confidence:.2f})>"


class ComplianceStatus(str, enum.Enum):
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    UNCERTAIN = "uncertain"


class PPEComplianceResult(Base):
    __tablename__ = "ppe_compliance_results"
    
    id = Column(Integer, primary_key=True, index=True)
    media_file_id = Column(Integer, ForeignKey("media_files.id"), nullable=False, index=True)
    worker_detection_id = Column(Integer, ForeignKey("detections.id"), nullable=False, index=True)
    helmet_detected = Column(Boolean, nullable=False, default=False)
    vest_detected = Column(Boolean, nullable=False, default=False)
    helmet_confidence = Column(Float, nullable=True)
    vest_confidence = Column(Float, nullable=True)
    compliance_status = Column(SQLEnum(ComplianceStatus), nullable=False, index=True)
    spatial_analysis = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    media_file = relationship("MediaFile", back_populates="ppe_compliance_results")
    worker_detection = relationship("Detection", back_populates="ppe_compliance_as_worker", foreign_keys=[worker_detection_id])
    
    def __repr__(self):
        return f"<PPEComplianceResult(id={self.id}, status={self.compliance_status})>"
