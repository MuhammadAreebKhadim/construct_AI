"""
Detection and PPE Compliance Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# Enums
class DetectionType(str, Enum):
    WORKER = "worker"
    PPE = "ppe"
    HAZARD = "hazard"
    EQUIPMENT = "equipment"


class ComplianceStatus(str, Enum):
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    UNCERTAIN = "uncertain"


class ViolationType(str, Enum):
    MISSING_PPE = "missing_ppe"
    HAZARD_DETECTED = "hazard_detected"
    UNSAFE_CONDITION = "unsafe_condition"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    FALSE_POSITIVE = "false_positive"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# Detection Schemas
class DetectionBase(BaseModel):
    class_name: str = Field(..., description="Object class name (e.g., 'person', 'hardhat')")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence score")
    bbox_x1: float = Field(..., description="Bounding box top-left x coordinate")
    bbox_y1: float = Field(..., description="Bounding box top-left y coordinate")
    bbox_x2: float = Field(..., description="Bounding box bottom-right x coordinate")
    bbox_y2: float = Field(..., description="Bounding box bottom-right y coordinate")
    detection_type: DetectionType = Field(..., description="Type of detection")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional detection metadata")


class DetectionCreate(DetectionBase):
    media_file_id: int = Field(..., description="ID of the media file")


class DetectionResponse(DetectionBase):
    id: int
    media_file_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# PPE Compliance Schemas
class PPEComplianceBase(BaseModel):
    helmet_detected: bool = Field(..., description="Whether helmet/hardhat was detected")
    vest_detected: bool = Field(..., description="Whether safety vest was detected")
    helmet_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Helmet detection confidence")
    vest_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Vest detection confidence")
    compliance_status: ComplianceStatus = Field(..., description="Overall compliance status")
    spatial_analysis: Optional[Dict[str, Any]] = Field(None, description="Spatial analysis metadata")


class PPEComplianceCreate(PPEComplianceBase):
    media_file_id: int
    worker_detection_id: int


class PPEComplianceResponse(PPEComplianceBase):
    id: int
    media_file_id: int
    worker_detection_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Safety Violation Schemas
class SafetyViolationBase(BaseModel):
    violation_type: ViolationType = Field(..., description="Type of safety violation")
    severity: Severity = Field(..., description="Violation severity level")
    description: str = Field(..., min_length=1, max_length=1000, description="Violation description")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence")
    detection_data: Optional[Dict[str, Any]] = Field(None, description="Detection data (bboxes, classes)")


class SafetyViolationCreate(SafetyViolationBase):
    media_file_id: int
    inspection_id: int


class SafetyViolationReviewUpdate(BaseModel):
    review_status: ReviewStatus = Field(..., description="Review decision")
    reviewer_notes: Optional[str] = Field(None, max_length=1000, description="Inspector notes")


class SafetyViolationResponse(SafetyViolationBase):
    id: int
    media_file_id: int
    inspection_id: int
    review_status: ReviewStatus
    reviewed_by: Optional[int]
    reviewed_at: Optional[datetime]
    reviewer_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Media File Schemas
class MediaFileResponse(BaseModel):
    id: int
    inspection_id: int
    file_name: str
    file_path: str
    file_type: str
    file_size: int
    mime_type: str
    processing_status: ProcessingStatus
    processed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Detection Results Aggregate Schema
class DetectionResultsResponse(BaseModel):
    """Complete detection results for a media file"""
    media_file: MediaFileResponse
    detections: List[DetectionResponse]
    ppe_compliance_results: List[PPEComplianceResponse]
    violations: List[SafetyViolationResponse]
    summary: Dict[str, Any] = Field(..., description="Detection summary statistics")


class InspectionDetectionSummary(BaseModel):
    """Summary of all detections for an inspection"""
    inspection_id: int
    total_media_files: int
    total_detections: int
    total_workers_detected: int
    total_violations: int
    pending_reviews: int
    compliance_rate: float = Field(..., ge=0.0, le=1.0, description="Overall compliance rate")
    detection_results: List[DetectionResultsResponse]


# Detection Trigger Request
class DetectionTriggerRequest(BaseModel):
    """Request to trigger detection on uploaded media"""
    media_file_id: Optional[int] = Field(None, description="Existing media file ID")
    confidence_threshold: Optional[float] = Field(0.35, ge=0.0, le=1.0, description="Detection confidence threshold")
    enable_spatial_analysis: bool = Field(True, description="Enable spatial PPE analysis")
    save_annotated_image: bool = Field(True, description="Save annotated image with bounding boxes")


class DetectionTriggerResponse(BaseModel):
    """Response from detection trigger"""
    success: bool
    message: str
    media_file_id: int
    processing_status: ProcessingStatus
    detections_count: int
    violations_count: int
    annotated_image_path: Optional[str] = None
