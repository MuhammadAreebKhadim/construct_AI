from typing import List
from sqlalchemy.orm import Session

from app.models.construction_site import ConstructionSite, SiteStatus
from app.repositories.base import BaseRepository


class SiteRepository(BaseRepository[ConstructionSite]):
    def __init__(self, db: Session):
        super().__init__(ConstructionSite, db)
    
    def get_by_status(self, status: SiteStatus, skip: int = 0, limit: int = 100) -> List[ConstructionSite]:
        """Get sites by status."""
        return (
            self.db.query(ConstructionSite)
            .filter(ConstructionSite.status == status)
            .offset(skip)
            .limit(limit)
            .all()
        )
    
    def get_by_manager(self, manager_id: int, skip: int = 0, limit: int = 100) -> List[ConstructionSite]:
        """Get sites managed by a specific user."""
        return (
            self.db.query(ConstructionSite)
            .filter(ConstructionSite.site_manager_id == manager_id)
            .offset(skip)
            .limit(limit)
            .all()
        )
