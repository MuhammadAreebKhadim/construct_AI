from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.construction_site import ConstructionSite, SiteStatus
from app.models.inspection import Inspection, InspectionStatus
from app.models.safety_violation import SafetyViolation, ReviewStatus as ViolationReviewStatus, Severity
from app.api.deps import get_current_active_user
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get dashboard statistics.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Dashboard statistics including sites, inspections, violations, and compliance
    """
    # Site statistics
    total_sites = db.query(ConstructionSite).count()
    active_sites = db.query(ConstructionSite).filter(
        ConstructionSite.status == SiteStatus.ACTIVE
    ).count()
    
    # Inspection statistics
    total_inspections = db.query(Inspection).count()
    pending_inspections = db.query(Inspection).filter(
        Inspection.status.in_([
            InspectionStatus.DRAFT,
            InspectionStatus.SCHEDULED,
            InspectionStatus.IN_PROGRESS
        ])
    ).count()
    completed_inspections = db.query(Inspection).filter(
        Inspection.status == InspectionStatus.COMPLETED
    ).count()
    
    # Violation statistics
    total_violations = db.query(SafetyViolation).count()
    critical_violations = db.query(SafetyViolation).filter(
        SafetyViolation.severity == Severity.CRITICAL,
        SafetyViolation.review_status == ViolationReviewStatus.PENDING
    ).count()
    pending_review_violations = db.query(SafetyViolation).filter(
        SafetyViolation.review_status == ViolationReviewStatus.PENDING
    ).count()
    confirmed_violations = db.query(SafetyViolation).filter(
        SafetyViolation.review_status == ViolationReviewStatus.CONFIRMED
    ).count()
    
    # Calculate compliance rate
    # Only calculate if we have completed inspections
    compliance_rate = 0
    if completed_inspections > 0:
        # Simple calculation: inspections without confirmed violations / total completed
        inspections_with_violations = db.query(SafetyViolation.inspection_id).filter(
            SafetyViolation.review_status == ViolationReviewStatus.CONFIRMED
        ).distinct().count()
        
        compliant_inspections = completed_inspections - inspections_with_violations
        compliance_rate = round((compliant_inspections / completed_inspections) * 100, 1)
    
    return {
        "total_sites": total_sites,
        "active_sites": active_sites,
        "total_inspections": total_inspections,
        "pending_inspections": pending_inspections,
        "completed_inspections": completed_inspections,
        "total_violations": total_violations,
        "critical_violations": critical_violations,
        "pending_review_violations": pending_review_violations,
        "confirmed_violations": confirmed_violations,
        "compliance_rate": compliance_rate
    }


@router.get("/recent-inspections")
def get_recent_inspections(
    limit: int = 5,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get recent inspections for dashboard.
    
    Args:
        limit: Number of inspections to return
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        List of recent inspections with site information
    """
    inspections = (
        db.query(Inspection)
        .join(ConstructionSite)
        .order_by(Inspection.created_at.desc())
        .limit(limit)
        .all()
    )
    
    return [
        {
            "id": insp.id,
            "title": insp.title,
            "site_name": insp.site.name,
            "site_id": insp.site_id,
            "status": insp.status.value,
            "inspection_date": insp.inspection_date.isoformat(),
            "created_at": insp.created_at.isoformat()
        }
        for insp in inspections
    ]


@router.get("/critical-violations")
def get_critical_violations(
    limit: int = 5,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get critical violations for dashboard.
    
    Args:
        limit: Number of violations to return
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        List of critical violations
    """
    violations = (
        db.query(SafetyViolation)
        .join(Inspection)
        .join(ConstructionSite)
        .filter(SafetyViolation.severity == Severity.CRITICAL)
        .filter(SafetyViolation.review_status == ViolationReviewStatus.PENDING)
        .order_by(SafetyViolation.created_at.desc())
        .limit(limit)
        .all()
    )
    
    return [
        {
            "id": viol.id,
            "description": viol.description,
            "severity": viol.severity.value,
            "site_name": viol.inspection.site.name,
            "inspection_id": viol.inspection_id,
            "created_at": viol.created_at.isoformat()
        }
        for viol in violations
    ]
