from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Enum as SQLEnum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class SiteStatus(str, enum.Enum):
    PLANNING = "planning"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ConstructionSite(Base):
    __tablename__ = "construction_sites"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    location = Column(String(500), nullable=False)
    city = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    site_manager_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    start_date = Column(Date, nullable=True)
    expected_completion_date = Column(Date, nullable=True)
    status = Column(SQLEnum(SiteStatus), nullable=False, default=SiteStatus.PLANNING, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    site_manager = relationship("User", back_populates="managed_sites", foreign_keys=[site_manager_id])
    inspections = relationship("Inspection", back_populates="site", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="site")
    
    def __repr__(self):
        return f"<ConstructionSite(id={self.id}, name={self.name}, status={self.status})>"
