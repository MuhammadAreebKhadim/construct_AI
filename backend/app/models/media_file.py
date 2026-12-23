from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class FileType(str, enum.Enum):
    IMAGE = "image"
    VIDEO = "video"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MediaFile(Base):
    __tablename__ = "media_files"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(SQLEnum(FileType), nullable=False, index=True)
    file_size = Column(BigInteger, nullable=False)
    mime_type = Column(String(100), nullable=False)
    processing_status = Column(SQLEnum(ProcessingStatus), nullable=False, default=ProcessingStatus.PENDING, index=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    inspection = relationship("Inspection", back_populates="media_files")
    detections = relationship("Detection", back_populates="media_file", cascade="all, delete-orphan")
    ppe_compliance_results = relationship("PPEComplianceResult", back_populates="media_file", cascade="all, delete-orphan")
    violations = relationship("SafetyViolation", back_populates="media_file", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<MediaFile(id={self.id}, file_name={self.file_name}, status={self.processing_status})>"
