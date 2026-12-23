from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SITE_MANAGER = "site_manager"
    SAFETY_OFFICER = "safety_officer"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.SAFETY_OFFICER)
    is_active = Column(Boolean, default=True, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    managed_sites = relationship("ConstructionSite", back_populates="site_manager", foreign_keys="ConstructionSite.site_manager_id")
    inspections = relationship("Inspection", back_populates="inspector", foreign_keys="Inspection.inspector_id")
    reviewed_violations = relationship("SafetyViolation", back_populates="reviewer", foreign_keys="SafetyViolation.reviewed_by")
    assigned_actions = relationship("CorrectiveAction", back_populates="assignee", foreign_keys="CorrectiveAction.assigned_to")
    generated_reports = relationship("Report", back_populates="generator", foreign_keys="Report.generated_by")
    notifications = relationship("Notification", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"
