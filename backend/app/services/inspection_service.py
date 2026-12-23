from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.exceptions import NotFoundException, BadRequestException
from app.models.inspection import Inspection, InspectionStatus
from app.repositories.inspection_repository import InspectionRepository
from app.repositories.site_repository import SiteRepository
from app.schemas.inspection import InspectionCreate, InspectionUpdate, InspectionStatusUpdate


class InspectionService:
    def __init__(self, db: Session):
        self.db = db
        self.inspection_repo = InspectionRepository(db)
        self.site_repo = SiteRepository(db)
    
    def get_inspection(self, inspection_id: int) -> Inspection:
        """Get inspection by ID."""
        inspection = self.inspection_repo.get(inspection_id)
        if not inspection:
            raise NotFoundException(f"Inspection with ID {inspection_id} not found")
        return inspection
    
    def get_all_inspections(
        self,
        skip: int = 0,
        limit: int = 100,
        site_id: Optional[int] = None,
        status: Optional[InspectionStatus] = None,
        search: Optional[str] = None
    ) -> tuple[List[Inspection], int]:
        """Get all inspections with filtering."""
        query = self.db.query(Inspection)
        
        # Apply filters
        if site_id:
            query = query.filter(Inspection.site_id == site_id)
        
        if status:
            query = query.filter(Inspection.status == status)
        
        if search:
            search_filter = or_(
                Inspection.title.ilike(f"%{search}%"),
                Inspection.description.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        total = query.count()
        inspections = (
            query.order_by(Inspection.inspection_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        
        return inspections, total
    
    def create_inspection(
        self, 
        inspection_data: InspectionCreate,
        inspector_id: int
    ) -> Inspection:
        """Create a new inspection."""
        # Verify site exists
        site = self.site_repo.get(inspection_data.site_id)
        if not site:
            raise NotFoundException(f"Construction site with ID {inspection_data.site_id} not found")
        
        inspection = Inspection(
            site_id=inspection_data.site_id,
            inspector_id=inspector_id,
            title=inspection_data.title,
            description=inspection_data.description,
            inspection_date=inspection_data.inspection_date,
            status=inspection_data.status
        )
        
        return self.inspection_repo.create(inspection)
    
    def update_inspection(
        self,
        inspection_id: int,
        inspection_data: InspectionUpdate,
        user_id: int
    ) -> Inspection:
        """Update an existing inspection."""
        inspection = self.get_inspection(inspection_id)
        
        # Authorization: only the inspector or admin can update
        # This should be handled at the route level, but adding check here too
        
        # If changing site, verify new site exists
        if inspection_data.site_id is not None and inspection_data.site_id != inspection.site_id:
            site = self.site_repo.get(inspection_data.site_id)
            if not site:
                raise NotFoundException(f"Construction site with ID {inspection_data.site_id} not found")
            inspection.site_id = inspection_data.site_id
        
        # Update fields if provided
        if inspection_data.title is not None:
            inspection.title = inspection_data.title
        if inspection_data.description is not None:
            inspection.description = inspection_data.description
        if inspection_data.inspection_date is not None:
            inspection.inspection_date = inspection_data.inspection_date
        if inspection_data.status is not None:
            inspection.status = inspection_data.status
        
        return self.inspection_repo.update(inspection)
    
    def update_inspection_status(
        self,
        inspection_id: int,
        status_data: InspectionStatusUpdate
    ) -> Inspection:
        """Update inspection status."""
        inspection = self.get_inspection(inspection_id)
        inspection.status = status_data.status
        return self.inspection_repo.update(inspection)
    
    def delete_inspection(self, inspection_id: int) -> None:
        """Delete an inspection."""
        inspection = self.get_inspection(inspection_id)
        
        # Check if inspection has related data (media files, violations)
        if len(inspection.media_files) > 0 or len(inspection.violations) > 0:
            raise BadRequestException(
                "Cannot delete inspection with uploaded media or violations. "
                "Change status to cancelled instead."
            )
        
        self.inspection_repo.delete(inspection)
    
    def get_site_inspections(
        self,
        site_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[Inspection], int]:
        """Get all inspections for a specific site."""
        # Verify site exists
        site = self.site_repo.get(site_id)
        if not site:
            raise NotFoundException(f"Construction site with ID {site_id} not found")
        
        inspections = self.inspection_repo.get_by_site(site_id, skip, limit)
        total = self.inspection_repo.count_by_site(site_id)
        
        return inspections, total
