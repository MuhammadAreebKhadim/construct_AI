from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from app.models.inspection import InspectionStatus


class InspectionBase(BaseModel):
    site_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    inspection_date: date
    status: InspectionStatus = InspectionStatus.DRAFT


class InspectionCreate(InspectionBase):
    pass


class InspectionUpdate(BaseModel):
    site_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    inspection_date: Optional[date] = None
    status: Optional[InspectionStatus] = None


class InspectionResponse(InspectionBase):
    id: int
    inspector_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class InspectionWithSite(InspectionResponse):
    site_name: Optional[str] = None


class InspectionListResponse(BaseModel):
    inspections: list[InspectionResponse]
    total: int


class InspectionStatusUpdate(BaseModel):
    status: InspectionStatus
