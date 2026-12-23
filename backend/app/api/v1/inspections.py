from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.schemas.inspection import (
    InspectionCreate,
    InspectionUpdate,
    InspectionResponse,
    InspectionListResponse,
    InspectionStatusUpdate
)
from app.models.inspection import InspectionStatus
from app.services.inspection_service import InspectionService
from app.api.deps import get_current_active_user
from app.models.user import User

router = APIRouter(prefix="/inspections", tags=["Inspections"])


@router.get("", response_model=InspectionListResponse)
def get_all_inspections(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    site_id: Optional[int] = None,
    status: Optional[InspectionStatus] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get all inspections with optional filtering.
    
    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        site_id: Filter by construction site
        status: Filter by inspection status
        search: Search in title and description
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        InspectionListResponse with inspections and total count
    """
    inspection_service = InspectionService(db)
    inspections, total = inspection_service.get_all_inspections(
        skip=skip,
        limit=limit,
        site_id=site_id,
        status=status,
        search=search
    )
    
    return InspectionListResponse(
        inspections=[InspectionResponse.model_validate(insp) for insp in inspections],
        total=total
    )


@router.get("/{inspection_id}", response_model=InspectionResponse)
def get_inspection(
    inspection_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get inspection by ID.
    
    Args:
        inspection_id: Inspection ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Inspection data
    """
    inspection_service = InspectionService(db)
    inspection = inspection_service.get_inspection(inspection_id)
    return inspection


@router.post("", response_model=InspectionResponse)
def create_inspection(
    inspection_data: InspectionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new inspection.
    
    Args:
        inspection_data: Inspection creation data
        current_user: Current authenticated user (will be set as inspector)
        db: Database session
        
    Returns:
        Created inspection data
    """
    inspection_service = InspectionService(db)
    inspection = inspection_service.create_inspection(
        inspection_data,
        inspector_id=current_user.id
    )
    return inspection


@router.put("/{inspection_id}", response_model=InspectionResponse)
def update_inspection(
    inspection_id: int,
    inspection_data: InspectionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update inspection.
    
    Args:
        inspection_id: Inspection ID
        inspection_data: Inspection update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Updated inspection data
    """
    inspection_service = InspectionService(db)
    inspection = inspection_service.update_inspection(
        inspection_id,
        inspection_data,
        user_id=current_user.id
    )
    return inspection


@router.patch("/{inspection_id}/status", response_model=InspectionResponse)
def update_inspection_status(
    inspection_id: int,
    status_data: InspectionStatusUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update inspection status.
    
    Args:
        inspection_id: Inspection ID
        status_data: Status update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Updated inspection data
    """
    inspection_service = InspectionService(db)
    inspection = inspection_service.update_inspection_status(inspection_id, status_data)
    return inspection


@router.delete("/{inspection_id}")
def delete_inspection(
    inspection_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete inspection.
    Cannot delete inspections with uploaded media or violations.
    
    Args:
        inspection_id: Inspection ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Success message
    """
    inspection_service = InspectionService(db)
    inspection_service.delete_inspection(inspection_id)
    return {"message": f"Inspection {inspection_id} deleted successfully"}
