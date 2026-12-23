from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.schemas.construction_site import (
    ConstructionSiteCreate,
    ConstructionSiteUpdate,
    ConstructionSiteResponse,
    ConstructionSiteListResponse,
    SiteStatusUpdate
)
from app.models.construction_site import SiteStatus
from app.services.site_service import SiteService
from app.api.deps import get_current_active_user, require_site_manager_or_admin
from app.models.user import User

router = APIRouter(prefix="/sites", tags=["Construction Sites"])


@router.get("", response_model=ConstructionSiteListResponse)
def get_all_sites(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    status: Optional[SiteStatus] = None,
    search: Optional[str] = None,
    city: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get all construction sites with optional filtering.
    
    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        status: Filter by site status
        search: Search in name, location, description
        city: Filter by city
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        ConstructionSiteListResponse with sites and total count
    """
    site_service = SiteService(db)
    sites, total = site_service.get_all_sites(
        skip=skip,
        limit=limit,
        status=status,
        search=search,
        city=city
    )
    
    return ConstructionSiteListResponse(
        sites=[ConstructionSiteResponse.model_validate(site) for site in sites],
        total=total
    )


@router.get("/{site_id}", response_model=ConstructionSiteResponse)
def get_site(
    site_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get construction site by ID.
    
    Args:
        site_id: Site ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Construction site data
    """
    site_service = SiteService(db)
    site = site_service.get_site(site_id)
    return site


@router.post("", response_model=ConstructionSiteResponse, dependencies=[Depends(require_site_manager_or_admin)])
def create_site(
    site_data: ConstructionSiteCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new construction site (site manager or admin only).
    
    Args:
        site_data: Site creation data
        db: Database session
        
    Returns:
        Created site data
    """
    site_service = SiteService(db)
    site = site_service.create_site(site_data)
    return site


@router.put("/{site_id}", response_model=ConstructionSiteResponse, dependencies=[Depends(require_site_manager_or_admin)])
def update_site(
    site_id: int,
    site_data: ConstructionSiteUpdate,
    db: Session = Depends(get_db)
):
    """
    Update construction site (site manager or admin only).
    
    Args:
        site_id: Site ID
        site_data: Site update data
        db: Database session
        
    Returns:
        Updated site data
    """
    site_service = SiteService(db)
    site = site_service.update_site(site_id, site_data)
    return site


@router.patch("/{site_id}/status", response_model=ConstructionSiteResponse, dependencies=[Depends(require_site_manager_or_admin)])
def update_site_status(
    site_id: int,
    status_data: SiteStatusUpdate,
    db: Session = Depends(get_db)
):
    """
    Update site status (site manager or admin only).
    
    Args:
        site_id: Site ID
        status_data: Status update data
        db: Database session
        
    Returns:
        Updated site data
    """
    site_service = SiteService(db)
    site = site_service.update_site_status(site_id, status_data)
    return site


@router.delete("/{site_id}", dependencies=[Depends(require_site_manager_or_admin)])
def delete_site(
    site_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete construction site (site manager or admin only).
    Cannot delete sites with existing inspections.
    
    Args:
        site_id: Site ID
        db: Database session
        
    Returns:
        Success message
    """
    site_service = SiteService(db)
    site_service.delete_site(site_id)
    return {"message": f"Site {site_id} deleted successfully"}


@router.get("/{site_id}/statistics")
def get_site_statistics(
    site_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get statistics for a specific construction site.
    
    Args:
        site_id: Site ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Site statistics
    """
    site_service = SiteService(db)
    stats = site_service.get_site_statistics(site_id)
    return stats
