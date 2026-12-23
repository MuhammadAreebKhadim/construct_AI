import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Float, ForeignKey, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc)
class Site(Base):
    __tablename__="sites"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); name:Mapped[str]=mapped_column(String(180)); address:Mapped[str]=mapped_column(String(500),default=""); status:Mapped[str]=mapped_column(String(30),default="active"); manager_id:Mapped[str|None]=mapped_column(ForeignKey("users.id"),nullable=True); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Inspection(Base):
    __tablename__="inspections"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); site_id:Mapped[str]=mapped_column(ForeignKey("sites.id"),index=True); creator_id:Mapped[str]=mapped_column(ForeignKey("users.id")); title:Mapped[str]=mapped_column(String(180)); status:Mapped[str]=mapped_column(String(30),default="created"); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class MediaFile(Base):
    __tablename__="media_files"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); inspection_id:Mapped[str]=mapped_column(ForeignKey("inspections.id"),index=True); filename:Mapped[str]=mapped_column(String(255)); path:Mapped[str]=mapped_column(String(800)); mime_type:Mapped[str]=mapped_column(String(100)); size_bytes:Mapped[int]=mapped_column(Integer); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Detection(Base):
    __tablename__="detections"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); media_id:Mapped[str]=mapped_column(ForeignKey("media_files.id"),index=True); label:Mapped[str]=mapped_column(String(100)); confidence:Mapped[float]=mapped_column(Float); bbox:Mapped[dict]=mapped_column(JSON); model_name:Mapped[str]=mapped_column(String(200)); model_version:Mapped[str]=mapped_column(String(80)); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Violation(Base):
    __tablename__="violations"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); inspection_id:Mapped[str]=mapped_column(ForeignKey("inspections.id"),index=True); detection_id:Mapped[str|None]=mapped_column(ForeignKey("detections.id"),nullable=True); category:Mapped[str]=mapped_column(String(120)); status:Mapped[str]=mapped_column(String(30),default="pending_review"); notes:Mapped[str]=mapped_column(Text,default=""); reviewer_id:Mapped[str|None]=mapped_column(ForeignKey("users.id"),nullable=True); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class RiskAssessment(Base):
    __tablename__="risk_assessments"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); inspection_id:Mapped[str]=mapped_column(ForeignKey("inspections.id"),index=True); category:Mapped[str]=mapped_column(String(120)); severity:Mapped[str]=mapped_column(String(30)); confidence:Mapped[float]=mapped_column(Float); explanation:Mapped[str]=mapped_column(Text); action:Mapped[str]=mapped_column(Text); rule_version:Mapped[str]=mapped_column(String(40),default="1"); review_status:Mapped[str]=mapped_column(String(30),default="pending_review")
class Recommendation(Base):
    __tablename__="recommendations"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); risk_id:Mapped[str]=mapped_column(ForeignKey("risk_assessments.id")); action:Mapped[str]=mapped_column(Text); status:Mapped[str]=mapped_column(String(30),default="open"); assignee_id:Mapped[str|None]=mapped_column(ForeignKey("users.id"),nullable=True)
class Report(Base):
    __tablename__="reports"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); site_id:Mapped[str]=mapped_column(ForeignKey("sites.id")); inspection_id:Mapped[str|None]=mapped_column(ForeignKey("inspections.id"),nullable=True); path:Mapped[str]=mapped_column(String(800)); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Notification(Base):
    __tablename__="notifications"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid); user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True); message:Mapped[str]=mapped_column(Text); read_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
