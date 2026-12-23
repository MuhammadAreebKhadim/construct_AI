from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.core.exceptions import NotFoundException, BadRequestException
from app.models.construction_site import ConstructionSite, SiteStatus
from app.repositories.site_repository import SiteRepository
from app.schemas.construction_site import ConstructionSiteCreate, ConstructionSiteUpdate, SiteStatusUpdate


class SiteService:
    def __init__(self, db: Session):
        self.db = db
        self.site_repo = SiteRepository(db)
    
    def get_site(self, site_id: int) -> ConstructionSite:
        """Get site by ID."""
        site = self.site_repo.get(site_id)
        if not site:
            raise NotFoundException(f"Construction site with ID {site_id} not found")
        return site
    
    def get_all_sites(
        self, 
        skip: int = 0, 
        limit: int = 100,
        status: Optional[SiteStatus] = None,
        search: Optional[str] = None,
        city: Optional[str] = None
    ) -> tuple[List[ConstructionSite], int]:
        """Get all sites with filtering."""
        query = self.db.query(ConstructionSite)
        
        # Apply filters
        if status:
            query = query.filter(ConstructionSite.status == status)
        
        if city:
            query = query.filter(ConstructionSite.city == city)
        
        if search:
            search_filter = or_(
                ConstructionSite.name.ilike(f"%{search}%"),
                ConstructionSite.location.ilike(f"%{search}%"),
                ConstructionSite.description.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        total = query.count()
        sites = query.order_by(ConstructionSite.created_at.desc()).offset(skip).limit(limit).all()
        
        return sites, total
    
    def create_site(self, site_data: ConstructionSiteCreate) -> ConstructionSite:
        """Create a new construction site."""
        # Validate dates
        if site_data.start_date and site_data.expected_completion_date:
            if site_data.expected_completion_date < site_data.start_date:
                raise BadRequestException("Expected completion date cannot be before start date")
        
        site = ConstructionSite(
            name=site_data.name,
            location=site_data.location,
            city=site_data.city,
            description=site_data.description,
            site_manager_id=site_data.site_manager_id,
            start_date=site_data.start_date,
            expected_completion_date=site_data.expected_completion_date,
            status=site_data.status
        )
        
        return self.site_repo.create(site)
    
    def update_site(self, site_id: int, site_data: ConstructionSiteUpdate) -> ConstructionSite:
        """Update an existing construction site."""
        site = self.get_site(site_id)
        
        # Update fields if provided
        if site_data.name is not None:
            site.name = site_data.name
        if site_data.location is not None:
            site.location = site_data.location
        if site_data.city is not None:
            site.city = site_data.city
        if site_data.description is not None:
            site.description = site_data.description
        if site_data.site_manager_id is not None:
            site.site_manager_id = site_data.site_manager_id
        if site_data.start_date is not None:
            site.start_date = site_data.start_date
        if site_data.expected_completion_date is not None:
            site.expected_completion_date = site_data.expected_completion_date
        if site_data.status is not None:
            site.status = site_data.status
        
        # Validate dates
        if site.start_date and site.expected_completion_date:
            if site.expected_completion_date < site.start_date:
                raise BadRequestException("Expected completion date cannot be before start date")
        
        return self.site_repo.update(site)
    
    def update_site_status(self, site_id: int, status_data: SiteStatusUpdate) -> ConstructionSite:
        """Update site status."""
        site = self.get_site(site_id)
        site.status = status_data.status
        return self.site_repo.update(site)
    
    def delete_site(self, site_id: int) -> None:
        """
        Delete a construction site.
        Will fail if site has inspections due to foreign key constraints.
        """
        site = self.get_site(site_id)
        
        # Check if site has inspections
        if len(site.inspections) > 0:
            raise BadRequestException(
                f"Cannot delete site with existing inspections. "
                f"Archive the site instead or delete inspections first."
            )
        
        self.site_repo.delete(site)
    
    def get_site_statistics(self, site_id: int) -> dict:
        """Get statistics for a specific site."""
        site = self.get_site(site_id)
        
        total_inspections = len(site.inspections)
        completed_inspections = sum(1 for insp in site.inspections if insp.status == "completed")
        pending_inspections = sum(1 for insp in site.inspections if insp.status in ["draft", "scheduled", "in_progress"])
        
        return {
            "total_inspections": total_inspections,
            "completed_inspections": completed_inspections,
            "pending_inspections": pending_inspections,
            "site_status": site.status.value
        }
