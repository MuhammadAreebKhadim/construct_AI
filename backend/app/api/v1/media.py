"""
Media Upload and AI Detection Endpoints
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import os
from pathlib import Path

from app.database import get_db
from app.models.user import User
from app.models.inspection import Inspection, InspectionStatus
from app.models.media_file import MediaFile, FileType, ProcessingStatus
from app.models.detection import Detection, PPEComplianceResult, DetectionType, ComplianceStatus
from app.models.safety_violation import SafetyViolation, ViolationType, Severity, ReviewStatus
from app.api.deps import get_current_user
from app.schemas.detection import (
    MediaFileResponse,
    DetectionTriggerRequest,
    DetectionTriggerResponse,
    DetectionResultsResponse,
    InspectionDetectionSummary,
    SafetyViolationReviewUpdate,
    SafetyViolationResponse,
    DetectionResponse,
    PPEComplianceResponse
)
from app.services.file_storage_service import file_storage_service
from app.services.ai_detection_service import AIDetectionService, ModelConfig
from app.services.ppe_compliance_service import PPEComplianceService


router = APIRouter(prefix="/media", tags=["media"])


# Constants
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


@router.get("/inspections/{inspection_id}/media", response_model=List[MediaFileResponse])
def get_inspection_media_files(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all media files for an inspection.
    
    Returns list of all uploaded media files with their processing status.
    """
    # Check inspection exists and access
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inspection {inspection_id} not found"
        )
    
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this inspection's media"
        )
    
    # Get all media files
    media_files = db.query(MediaFile).filter(
        MediaFile.inspection_id == inspection_id
    ).order_by(MediaFile.created_at.desc()).all()
    
    return media_files


@router.post("/upload", response_model=MediaFileResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    inspection_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload media file (image) for an inspection.
    
    - **inspection_id**: Inspection ID to associate media with
    - **file**: Image file (JPEG, PNG) up to 50MB
    
    Returns the created media file record with processing status PENDING.
    """
    # Validate inspection exists and user has access
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inspection {inspection_id} not found"
        )
    
    # Check user is inspector or has access
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to upload media for this inspection"
        )
    
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Check file size
    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE / (1024*1024):.0f}MB"
        )
    
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty"
        )
    
    # Save file
    try:
        file_path, actual_size = file_storage_service.save_uploaded_file(
            file.file,
            file.filename,
            inspection_id
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Validate image
    absolute_path = file_storage_service.get_file_path(file_path)
    is_valid, error_msg = file_storage_service.validate_image(str(absolute_path))
    
    if not is_valid:
        # Delete invalid file
        file_storage_service.delete_file(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    
    # Create media file record
    media_file = MediaFile(
        inspection_id=inspection_id,
        file_name=file.filename,
        file_path=file_path,
        file_type=FileType.IMAGE,
        file_size=actual_size,
        mime_type=file.content_type,
        processing_status=ProcessingStatus.PENDING
    )
    
    db.add(media_file)
    db.commit()
    db.refresh(media_file)
    
    return media_file


@router.post("/{media_file_id}/detect", response_model=DetectionTriggerResponse)
async def trigger_detection(
    media_file_id: int,
    request: DetectionTriggerRequest = DetectionTriggerRequest(),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Trigger AI detection on uploaded media file.
    
    - Runs YOLOv8 object detection
    - Performs PPE compliance analysis
    - Creates safety violation records for non-compliant workers
    - Saves annotated image with bounding boxes
    
    **All violations start with review_status=PENDING and require human review.**
    """
    # Get media file
    media_file = db.query(MediaFile).filter(MediaFile.id == media_file_id).first()
    if not media_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Media file {media_file_id} not found"
        )
    
    # Check access
    inspection = media_file.inspection
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to run detection on this media"
        )
    
    # Check if already processed
    if media_file.processing_status == ProcessingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Detection already completed for this media file. Delete existing detections to re-run."
        )
    
    # Update status to PROCESSING
    media_file.processing_status = ProcessingStatus.PROCESSING
    db.commit()
    
    try:
        # Initialize AI detection service
        print(f"🤖 Initializing AI detection service for media file {media_file_id}")
        ai_service = AIDetectionService()
        
        # Load model
        print(f"📦 Loading YOLOv8 model...")
        if not ai_service.load_model():
            raise Exception("Failed to load AI model")
        print(f"✅ Model loaded successfully")
        
        # Get file path
        image_path = file_storage_service.get_file_path(media_file.file_path)
        print(f"📂 Image path: {image_path}")
        
        if not image_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Media file not found on disk: {image_path}"
            )
        
        # Run detection
        print(f"🔍 Running detection on {image_path.name}...")
        detections_data = ai_service.detect_objects(str(image_path))
        print(f"✅ Detection complete: {len(detections_data)} objects found")
        
        # Save detections to database
        detection_records = []
        person_detections = []
        ppe_detections = []
        
        for det in detections_data:
            detection_record = Detection(
                media_file_id=media_file.id,
                class_name=det["class_name"],
                confidence=det["confidence"],
                bbox_x1=det["bbox"]["x1"],
                bbox_y1=det["bbox"]["y1"],
                bbox_x2=det["bbox"]["x2"],
                bbox_y2=det["bbox"]["y2"],
                detection_type=DetectionType.WORKER if det["class_name"] == "person" else
                              DetectionType.PPE if det["class_name"] in ["hardhat", "safety vest", "gloves", "goggles", "safety shoes"] else
                              DetectionType.HAZARD if det["class_name"].startswith("no-") else
                              DetectionType.EQUIPMENT,
                metadata={"image_width": det.get("image_width"), "image_height": det.get("image_height")}
            )
            db.add(detection_record)
            detection_records.append(detection_record)
            
            if det["class_name"] == "person":
                person_detections.append(detection_record)
            elif det["class_name"] in ["hardhat", "safety vest", "gloves", "goggles"]:
                ppe_detections.append(detection_record)
        
        # Commit detections to get IDs
        db.commit()
        
        # Analyze PPE compliance if enabled
        violations_count = 0
        if request.enable_spatial_analysis and person_detections:
            # Initialize PPE compliance service with database session
            ppe_service = PPEComplianceService(db)
            
            # Analyze compliance for all workers in this media file
            compliance_summary = ppe_service.analyze_media_file_compliance(
                media_file.id,
                inspection.id
            )
            
            violations_count = compliance_summary["potential_violations"]
        
        # Save annotated image if requested
        annotated_image_path = None
        if request.save_annotated_image:
            annotated_image = ai_service.annotate_image(str(image_path), detections_data)
            annotated_path = file_storage_service.save_annotated_image(
                media_file.file_path,
                annotated_image,
                inspection.id
            )
            annotated_image_path = annotated_path
        
        # Update media file status
        media_file.processing_status = ProcessingStatus.COMPLETED
        from datetime import datetime
        media_file.processed_at = datetime.now()
        
        db.commit()
        
        print(f"✅ Detection pipeline complete for media file {media_file_id}")
        print(f"   Objects detected: {len(detection_records)}")
        print(f"   Violations found: {violations_count}")
        
        return DetectionTriggerResponse(
            success=True,
            message=f"Detection completed: {len(detection_records)} objects detected, {violations_count} violations found",
            media_file_id=media_file.id,
            processing_status=ProcessingStatus.COMPLETED,
            detections_count=len(detection_records),
            violations_count=violations_count,
            annotated_image_path=annotated_image_path
        )
    
    except Exception as e:
        # Update status to FAILED
        print(f"❌ Detection failed for media file {media_file_id}: {str(e)}")
        import traceback
        traceback.print_exc()
        
        media_file.processing_status = ProcessingStatus.FAILED
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Detection failed: {str(e)}"
        )


@router.get("/{media_file_id}/results", response_model=DetectionResultsResponse)
def get_detection_results(
    media_file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detection results for a media file.
    
    Returns:
    - Media file info
    - All detections
    - PPE compliance results
    - Safety violations
    - Summary statistics
    """
    # Get media file with relationships
    media_file = db.query(MediaFile).filter(MediaFile.id == media_file_id).first()
    if not media_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Media file {media_file_id} not found"
        )
    
    # Check access
    inspection = media_file.inspection
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this media"
        )
    
    # Get detections
    detections = db.query(Detection).filter(Detection.media_file_id == media_file_id).all()
    
    # Get PPE compliance results
    ppe_results = db.query(PPEComplianceResult).filter(
        PPEComplianceResult.media_file_id == media_file_id
    ).all()
    
    # Get violations
    violations = db.query(SafetyViolation).filter(
        SafetyViolation.media_file_id == media_file_id
    ).all()
    
    # Calculate summary
    workers_detected = sum(1 for d in detections if d.class_name == "person")
    ppe_items_detected = sum(1 for d in detections if d.class_name in ["hardhat", "safety vest", "gloves", "goggles"])
    
    compliant_workers = sum(1 for r in ppe_results if r.compliance_status == ComplianceStatus.COMPLIANT)
    compliance_rate = (compliant_workers / len(ppe_results)) if ppe_results else 0.0
    
    summary = {
        "total_detections": len(detections),
        "workers_detected": workers_detected,
        "ppe_items_detected": ppe_items_detected,
        "total_violations": len(violations),
        "pending_reviews": sum(1 for v in violations if v.review_status == ReviewStatus.PENDING),
        "compliance_rate": compliance_rate,
        "processing_status": media_file.processing_status.value
    }
    
    return DetectionResultsResponse(
        media_file=media_file,
        detections=[DetectionResponse.model_validate(d) for d in detections],
        ppe_compliance_results=[PPEComplianceResponse.model_validate(r) for r in ppe_results],
        violations=[SafetyViolationResponse.model_validate(v) for v in violations],
        summary=summary
    )


@router.get("/inspections/{inspection_id}/summary", response_model=InspectionDetectionSummary)
def get_inspection_detection_summary(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detection summary for entire inspection (all media files).
    
    Useful for displaying inspection-level statistics.
    """
    # Check inspection exists and access
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inspection {inspection_id} not found"
        )
    
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this inspection"
        )
    
    # Get all media files for inspection
    media_files = db.query(MediaFile).filter(MediaFile.inspection_id == inspection_id).all()
    
    # Build detection results for each media file
    detection_results = []
    total_detections = 0
    total_workers = 0
    total_violations = 0
    pending_reviews = 0
    
    for media_file in media_files:
        detections = db.query(Detection).filter(Detection.media_file_id == media_file.id).all()
        ppe_results = db.query(PPEComplianceResult).filter(
            PPEComplianceResult.media_file_id == media_file.id
        ).all()
        violations = db.query(SafetyViolation).filter(
            SafetyViolation.media_file_id == media_file.id
        ).all()
        
        workers_detected = sum(1 for d in detections if d.class_name == "person")
        compliant_workers = sum(1 for r in ppe_results if r.compliance_status == ComplianceStatus.COMPLIANT)
        compliance_rate = (compliant_workers / len(ppe_results)) if ppe_results else 0.0
        
        summary = {
            "total_detections": len(detections),
            "workers_detected": workers_detected,
            "ppe_items_detected": sum(1 for d in detections if d.class_name in ["hardhat", "safety vest"]),
            "total_violations": len(violations),
            "pending_reviews": sum(1 for v in violations if v.review_status == ReviewStatus.PENDING),
            "compliance_rate": compliance_rate,
            "processing_status": media_file.processing_status.value
        }
        
        detection_results.append(DetectionResultsResponse(
            media_file=media_file,
            detections=[DetectionResponse.model_validate(d) for d in detections],
            ppe_compliance_results=[PPEComplianceResponse.model_validate(r) for r in ppe_results],
            violations=[SafetyViolationResponse.model_validate(v) for v in violations],
            summary=summary
        ))
        
        total_detections += len(detections)
        total_workers += workers_detected
        total_violations += len(violations)
        pending_reviews += sum(1 for v in violations if v.review_status == ReviewStatus.PENDING)
    
    # Calculate overall compliance rate
    all_ppe_results = db.query(PPEComplianceResult).join(MediaFile).filter(
        MediaFile.inspection_id == inspection_id
    ).all()
    compliant_count = sum(1 for r in all_ppe_results if r.compliance_status == ComplianceStatus.COMPLIANT)
    overall_compliance_rate = (compliant_count / len(all_ppe_results)) if all_ppe_results else 0.0
    
    return InspectionDetectionSummary(
        inspection_id=inspection_id,
        total_media_files=len(media_files),
        total_detections=total_detections,
        total_workers_detected=total_workers,
        total_violations=total_violations,
        pending_reviews=pending_reviews,
        compliance_rate=overall_compliance_rate,
        detection_results=detection_results
    )


@router.patch("/violations/{violation_id}/review", response_model=SafetyViolationResponse)
def review_violation(
    violation_id: int,
    review_update: SafetyViolationReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Review and update safety violation status.
    
    Allows inspectors to confirm or reject AI-detected violations.
    **Human review is mandatory** - all violations start as PENDING.
    """
    # Get violation
    violation = db.query(SafetyViolation).filter(SafetyViolation.id == violation_id).first()
    if not violation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Violation {violation_id} not found"
        )
    
    # Check access (inspector or supervisor/admin)
    inspection = violation.inspection
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to review this violation"
        )
    
    # Update violation
    violation.review_status = review_update.review_status
    violation.reviewer_notes = review_update.reviewer_notes
    violation.reviewed_by = current_user.id
    from datetime import datetime
    violation.reviewed_at = datetime.now()
    
    db.commit()
    db.refresh(violation)
    
    return SafetyViolationResponse.model_validate(violation)


@router.delete("/{media_file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media_file(
    media_file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete media file and all associated detections.
    
    Also deletes the physical file from disk.
    """
    print(f"🗑️ Delete request for media file {media_file_id}")
    
    # Get media file
    media_file = db.query(MediaFile).filter(MediaFile.id == media_file_id).first()
    if not media_file:
        print(f"❌ Media file {media_file_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Media file {media_file_id} not found"
        )
    
    print(f"   File: {media_file.file_name}")
    print(f"   Status: {media_file.processing_status.value}")
    
    # Check access
    inspection = media_file.inspection
    if inspection.inspector_id != current_user.id and current_user.role.value not in ["admin", "site_manager"]:
        print(f"❌ Permission denied for user {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this media"
        )
    
    try:
        # Delete physical file
        print(f"📂 Deleting physical file: {media_file.file_path}")
        file_storage_service.delete_file(media_file.file_path)
        print(f"✅ Physical file deleted")
    except Exception as e:
        print(f"⚠️ Failed to delete physical file: {e}")
        # Continue anyway - file might already be gone
    
    try:
        # Delete database record (cascades to detections, violations, etc.)
        print(f"🗄️ Deleting database record and cascaded data...")
        db.delete(media_file)
        db.commit()
        print(f"✅ Media file {media_file_id} deleted successfully")
    except Exception as e:
        print(f"❌ Database delete failed: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete media file: {str(e)}"
        )
    
    return None
