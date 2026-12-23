from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from app.models.construction_site import SiteStatus


class ConstructionSiteBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location: str = Field(..., min_length=1, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    site_manager_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_completion_date: Optional[date] = None
    status: SiteStatus = SiteStatus.PLANNING


class ConstructionSiteCreate(ConstructionSiteBase):
    pass


class ConstructionSiteUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    location: Optional[str] = Field(None, min_length=1, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    site_manager_id: Optional[int] = None
    start_date: Optional[date] = None
    expected_completion_date: Optional[date] = None
    status: Optional[SiteStatus] = None


class ConstructionSiteResponse(ConstructionSiteBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ConstructionSiteListResponse(BaseModel):
    sites: list[ConstructionSiteResponse]
    total: int


class SiteStatusUpdate(BaseModel):
    status: SiteStatus
