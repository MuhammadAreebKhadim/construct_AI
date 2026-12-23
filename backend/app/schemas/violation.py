from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, date
from app.models.safety_violation import ViolationType, Severity, ReviewStatus, ActionStatus


class SafetyViolationResponse(BaseModel):
    id: int
    media_file_id: int
    inspection_id: int
    violation_type: ViolationType
    severity: Severity
    description: str
    confidence: float
    detection_data: Optional[Dict[str, Any]] = None
    review_status: ReviewStatus
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    reviewer_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ViolationReviewRequest(BaseModel):
    review_status: ReviewStatus
    reviewer_notes: Optional[str] = None


class CorrectiveActionCreate(BaseModel):
    action_description: str = Field(..., min_length=1)
    assigned_to: Optional[int] = None
    due_date: Optional[date] = None


class CorrectiveActionUpdate(BaseModel):
    action_description: Optional[str] = Field(None, min_length=1)
    assigned_to: Optional[int] = None
    status: Optional[ActionStatus] = None
    due_date: Optional[date] = None
    completion_notes: Optional[str] = None


class CorrectiveActionResponse(BaseModel):
    id: int
    violation_id: int
    action_description: str
    assigned_to: Optional[int] = None
    status: ActionStatus
    due_date: Optional[date] = None
    completed_at: Optional[datetime] = None
    completion_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ViolationListResponse(BaseModel):
    violations: list[SafetyViolationResponse]
    total: int
