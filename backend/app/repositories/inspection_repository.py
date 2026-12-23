from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.inspection import Inspection, InspectionStatus
from app.repositories.base import BaseRepository


class InspectionRepository(BaseRepository[Inspection]):
    def __init__(self, db: Session):
        super().__init__(Inspection, db)
    
    def get_by_site(self, site_id: int, skip: int = 0, limit: int = 100) -> List[Inspection]:
        """Get inspections for a specific site."""
        return (
            self.db.query(Inspection)
            .filter(Inspection.site_id == site_id)
            .order_by(Inspection.inspection_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def get_by_inspector(self, inspector_id: int, skip: int = 0, limit: int = 100) -> List[Inspection]:
        """Get inspections by a specific inspector."""
        return (
            self.db.query(Inspection)
            .filter(Inspection.inspector_id == inspector_id)
            .order_by(Inspection.inspection_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def get_by_status(self, status: InspectionStatus, skip: int = 0, limit: int = 100) -> List[Inspection]:
        """Get inspections by status."""
        return (
            self.db.query(Inspection)
            .filter(Inspection.status == status)
            .order_by(Inspection.inspection_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def count_by_site(self, site_id: int) -> int:
        """Count inspections for a site."""
        return self.db.query(Inspection).filter(Inspection.site_id == site_id).count()
    
    def count_by_status(self, status: InspectionStatus) -> int:
        """Count inspections by status."""
        return self.db.query(Inspection).filter(Inspection.status == status).count()
