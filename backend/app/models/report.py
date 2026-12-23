from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLEnum, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class ReportType(str, enum.Enum):
    INSPECTION = "inspection"
    SITE_SUMMARY = "site_summary"
    VIOLATION_ANALYSIS = "violation_analysis"


class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=True, index=True)
    site_id = Column(Integer, ForeignKey("construction_sites.id"), nullable=True, index=True)
    generated_by = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    report_type = Column(SQLEnum(ReportType), nullable=False, index=True)
    report_data = Column(JSON, nullable=False)
    file_path = Column(String(500), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    inspection = relationship("Inspection", back_populates="reports")
    site = relationship("ConstructionSite", back_populates="reports")
    generator = relationship("User", back_populates="generated_reports", foreign_keys=[generated_by])
    
    def __repr__(self):
        return f"<Report(id={self.id}, type={self.report_type})>"
